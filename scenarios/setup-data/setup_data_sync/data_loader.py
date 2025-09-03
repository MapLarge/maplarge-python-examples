from maplargerest.endpoints import RestClient, items, RestError
from maplargerest.models import *
from typing import cast, Dict, Optional, Any
from maplargerest.models import CreateAccountRequest, CreateTableRequest, CreateCentralServerRequest, RestList, TableVersion, Import

class DataLoader:
    """
    Class that carries out the primary functions for checking accounts, importing data, and synchronizing
    tables from remote servers.
    """

    def __init__(self, config):
        """
        Initialization of the DataLoader instance with the given configuration
        """
        self.m: Dict[str, Optional[str]] = {
            'prev_message': None
        }
        self.config = config
        self.tgtHost = config['target']['server']
        self.username = config['target']['username']
        self.password = config['target']['password']
        self.requirements = config['dataRequirements']
        self.sync_servers = None
        if config['remoteServices'] is not None:
            self.sync_servers = config['remoteServices']['maplarge']
        self.client = RestClient(
            url=self.tgtHost,
            username=self.username,
            password=self.password
        )

    def clear_progress(self) -> None:
        """Erase the previous import progress."""
        self.m['prev_message'] = None


    def print_progress(self, imp: Import) -> None:
        """Display the import progress."""
        if self.m['prev_message'] != imp.message:
            print(f'\t\t{imp.message}')
            self.m['prev_message'] = imp.message


    def import_table(self, acct: str, tblname: str, tblurl: str, impopts) -> Any:
        """Create required table """
        import_ = self.client.tables.post(
            account=acct,
            name=tblname,
            body=CreateTableRequest(
                file_url=tblurl,
                options=impopts)
        )
        self.clear_progress()
        self.print_progress(import_)
        tables = items(self.client.follow(import_, "result",result_type=RestList,item_type=TableVersion,status_update=self.print_progress))
        return tables[0]


    def check_accounts(self) -> None:
        """
        Checks the listed accounts.  If they don't exist, this function creates them.
        """
        req_accts = self.requirements["accounts"]
        accts = items(self.client.accounts.list())
        for idx, acct in enumerate(req_accts):
            if any(a for a in accts if a.code == acct['name']):
                print(f'\tAccount {acct['name']} exists')
            else:
                print(f'\tAccount does not exist, creating {acct['name']}...')
                name = acct['name']
                descr = acct['description']
                self.client.accounts.post(
                    body=CreateAccountRequest(
                        code=name,
                        name=name,
                        description=descr)
                )


    def check_tables(self) -> None:
        """
        Checks the listed tables.  If they don't exist, this function creates them from the given data source and options
        """
        req_accts = self.requirements["accounts"]
        req_tables = self.requirements["tables"]
        for idx, acct in enumerate(req_accts):
            acct_name = acct['name']
            tables = items(self.client.tables.list(account=acct_name))
            if acct_name in req_tables:
                tbl_list = req_tables[acct_name]
                if tbl_list is None:
                    print("No tables for account ", acct_name)
                else:
                    for tidx, tbldef in enumerate(tbl_list):
                        tbl_name = tbldef['name']
                        tblid = f'{acct_name}/{tbl_name}'
                        if any(t for t in tables if t.short_table_id == tblid):
                            print(f'\tTable {tblid} found')
                        else:
                            print(f'\tImporting {tblid}')
                            try:
                                self.import_table(acct=acct_name, tblname=tbl_name, tblurl=tbldef['source'],
                                        impopts=tbldef['options'])
                            except:
                                self.import_table(acct=acct_name, tblname=tbl_name, tblurl=tbldef['source'], impopts=None)

    def check_intercluster(self) -> None:
        """
        Checks the intercluster setup. If missing any remote servers or table pairs, creates them.
        """
        if self.sync_servers is None:
            print("No intercluster servers configured")
            return
        # Make sure the target server has all the remote servers set up
        start_list = items(self.client.servers.list())
        remote_list = []
        for idx, sync_tgt in enumerate(self.sync_servers):
            tgt_url = self.sync_servers[sync_tgt]['url']
            indices = [i for i, x in enumerate(start_list) if x.target_url == tgt_url]
            if len(indices) > 0:
                print(f'\tRemote server for {sync_tgt} found')
                remote_svr = start_list[indices[0]]
                remote_tgt = lambda: None
                remote_tgt.name = sync_tgt
                remote_tgt.url = tgt_url
                remote_tgt.id = remote_svr.id_
                remote_list.append(remote_tgt)
            else:
                print(f'\t{sync_tgt} not found; creating new remote server...')
                try:
                    cs_resp = self.client.servers.post(body=CreateCentralServerRequest(
                        name=sync_tgt,
                        target_url=tgt_url,
                        auth_url=tgt_url,
                        auth_username=self.sync_servers[sync_tgt]['username'],
                        auth_password=self.sync_servers[sync_tgt]['password']
                    ))
                    cs_tgt = lambda: None
                    cs_tgt.name = sync_tgt
                    cs_tgt.url = tgt_url
                    cs_tgt.id = cs_resp.id_
                    remote_list.append(cs_tgt)
                except Exception as ex:
                    print(f'\tCreating new remote server {sync_tgt} failed...')
                    print(ex)

        # Walk through the sync table requirements and create the sync pairs, if required
        for idx, remote_tgt in enumerate(remote_list):
            tgt_name = remote_tgt.name
            tgt_id = remote_tgt.id
            sync_pairs = self.requirements['intercluster'][tgt_name]
            if sync_pairs is None:
                print(f'\t{tgt_name} has no sync pairs required; skipping...')
                continue
            all_pairs = items(self.client.table_pairs.list(server=tgt_id))
            curr_pairs = [p for p in all_pairs if p.central_table is not None]
            for idx, sync_group in enumerate(sync_pairs):
                sync_account = sync_group['account']
                sync_tables = sync_group['tables']
                for t in sync_tables:
                    existing = [c for c in curr_pairs if c.central_table.account.code == sync_account and c.central_table.name == t]
                    if len(existing) > 0:
                        print(f'\t{tgt_name}:{sync_account}/{t} already syncing...')
                        continue
                    try:
                        pair_res = self.client.table_pairs.post(server=tgt_id, body=CreateSyncedTablePairRequest(
                            sync_mode=[ SyncModeEnum.PULL, SyncModeEnum.ONCE],
                            central_table=TableReference(account=sync_account, name=t),
                            edge_table=TableReference(account=sync_account,name=t)
                        ))
                        print(f'\tCreated {sync_account}/{t} with table pair id {pair_res.id_}')
                    except Exception as ex:
                        print(f'\tCreating {sync_account}/{t} failed...')
                        print(ex)
