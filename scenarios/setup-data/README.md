# Local Development Quick Setup

This subproject is built around the following requirements:

- A developer needs to test some MapLarge extension code, using a variety of tables and data sources
- The extension has a specific set of accounts and tables that are required to fully operate
- There is a mix of development, staging, and product data that the developer needs in order to fully test
- The developer has a login on the production instance with at least **Viewer** permissions on the tables of interest
- The developer is running a new instance of MapLarge locally, using a `docker-compose.yaml` file.
## Overview

This utility is Python script, designed to be fire-and-forget, and made up of four primary parts:

- `requirements.txt`: The Python modules needed to carry out the operations
- `sync_data.py`: This is the main script.  It parses arguments, if any; loads the configuration file; and carries 
  out the main steps in order
- The configuration YAML:  This is file that contains your credentials to the relevant servers, lists the accounts and tables,
  and defines the remote tables that should be pulled to your target instance.  If no path is given as an argument, the 
  default file name used is `setup-sync.yaml`.
- `setup_data_sync`:  This directory is the local Python module that contains the core code for the sync checking and setup 
  process.  

The process uses the MapLarge Python REST client from pypi.org to carry out the steps.  The operations used are core MapLarge
Server functions and should be the same, regardless of the version of the REST client used.

## Data Synchronization

To successfully run this script, you need to gather the following information:

- The username, password, and local URL for your local MapLarge Server instance.  All of this should be available from the
  `docker-compose.yaml` file used to start the local instance.
- Credentials for a service account that is allowed direct login to each of the remote servers that you will be syncing from.
- A list of accounts that you'll need to begin with.  The example YAML file should be fairly comprehensive; adjust as necessary 
  for your requirements.
- A list of tables and file data source URLs that you'll require, if any.  The example YAML shows how these are configured.
- A list of accounts and table names that you need to synchronize, grouped by the source MapLarge server.

Once you have this information, perform the following steps to set up the data on your local instance:

1. Open `setup-sync.yaml`for editing, or copy to a new file
   - By default, the script will look for `setup-sync.yaml`; if that is the name of your config, you don't need to pass in
     a config file path argument
   - For illustrative purposes, the rest of this document will use the name `test-setup.yaml` as the name of the config
2. Edit the YAML file, setting the URLs, credentials, and accounts and tables as required.
3. If not started, start the local MapLarge Server instance that will be receiving the new data; this is your **target** server
   in the YAML file.
4. (Optional) Set up a Python virtual environment and use `pip` to install the modules from `requirements.txt`
5. Run the `sync_data.py` script
   ```shell
   $ ./sync_data.py -c test-setup.yaml
   ```
6. Monitor the terminal output of the script. This will display what tables and accounts have been found, and shows the steps
   being taken.

## Configuration

This section explains the parts of the configuration YAML file.

### `target`

The **target** section of the YAML is the MapLarge Server instance that will be receiving the data, getting the accounts 
set up, and will end up having the synchronized tables from the various sources.  In most cases, this is your local MapLarge Server
instance; however, this script can be used against remote targets, so the setup can be performed on a common server used by multiple
developers.

```yaml
target:
  server: http://localhost:7368
  username: root_user@ml.com
  password: local_maplarge_password
```

| Section      | Description                                                                                                                                                              |
|:-------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **server**   | This is the URL for the target system. Be sure if matches your local URL and port                                                                                        |
| **username** | This is the user that will be carrying out the setup on the target instance.  It must have SysAdmin privileges; the default `root_user@ml.com` is generally appropriate` |
| **password** | Password for the target sysadmin user                                                                                                                                    |

### `remoteServices`

This section defines the remote servers that will be used to pull data.  The subsection `maplarge` defines MapLarge Servers and their
access credentials.  These servers will be accessed via the REST API.

```yaml
remoteServices:
  maplarge:
    ml-dev:
      url: https://dev-instance.maplarge.net
      username: service_account_1@ml.com
      password: longsecurepasswordfor1
    ml-staging:
      url: https://staging-instance.example.org
      username: service_account_2@ml.com
      password: longsecurepasswordfor2
    ml-prod:
      url: https://prod-instance.example.org
      username: service_account_3@ml.com
      password: longsecurepasswordfor3
```

The config values, such as `ml-dev`, `ml-staging`, and `ml-prod`, are both nicknames and key values used to cross-reference the 
intercluster tables with their source servers. While the exact value is unimportant, be sure to use the exact same key for
the corresponding intercluster tables.

The `url`, `username`, and `password` settings are used the same way and have the same meaning as for the `target` server.

> **NOTE:**
>Unlike the `target` server, the user credentials for any of the remote MapLarge Server instances do _not_ need to have SysAdmin
privileges.  The user should have at least **Viewer** access for each of the accounts and tables in question, but no administrative
functions will be performed on these remote servers.  On the other hand, the user account to access these remote servers cannot be an SSO account; it must have direct-login access to 
the server in question.  

The next sections all go under the `dataRequirements:` section of the YAML file. These are the definitions used to modify the 
target server.

### `accounts`

In order to properly manage the table setup and access requirements, MapLarge Server requires that the target accounts for the
incoming tables be set up properly. This section defines the accounts to be created, if missing.

Practically speaking, it's an array of account names and account descriptions.  The setup script walks through these, checks for
existing accounts, and calls the account creation endpoints if needed.

```yaml
  accounts:
    - name: wx
      description: "Weather data sources"
    - name: shipping
      description: "Ship cargo tracking tables"
    - name: GFS
      description: "Global Forecast data"
    - name: world
      description: "General world geodata"
    - name: aviation
      description: "Aviation data"
```

### `tables`

This section defines data-sourced tables and the accounts under which they are created.  If there are any file-based imports
that need to be automatically carried out, this section is where they should be placed.

```yaml
  tables:
    aviation:
      - name: airports
        source: "https://<data-bucket>.s3.amazonaws.com/setup/csv/airports.csv.zip"
    world:
      - name: cities
        source: "https://<different-bucket>.s3.amazonaws.com/setup/csv/worldcities.csv"
      - name: 10m_urban_areas
        source: "https://<company-data>.s3.us-east-1.amazonaws.com/geodata/urban_areas_polys.shp.zip"
```

The `tables:` section is required if any tables of this type are to be created.  The next value is the account under which
the table should be created, and finally an array of `name` and `source` URLs used to create the table via import.

### `intercluster`

This section lays out the remote tables that are to be pulled into the target instance.

```yaml
  intercluster:
    ml-dev:
      - account: wx
        tables:
          - noaa_precip_forecast_24h
          - noaa_hurricane_tracks
          - temperature_forecast_12h
          - winds_at_alt_forecast_24h
    ml-staging:
      - account: GFS
        tables:
          - world_temp_forecast
          - world_precip_forecast
          - world_wind_forecast
          - world_cloudcover_forecast
    ml-prod:
      - account: aviation
        tables:
          - aircraft_tracking
          - airport_facility_geodata
          - aircraft_spec_data
      - account: shipping
        tables:
          - shipping_routes
          - vessel_tracking
          - port_schedules
```

This section works much like the `tables` definitions, with the added layer of the remote server key.  Generally speaking,
the section operations by grouping *target server* => *account* => *table names*.

When processed, the script searches for the account and table name locally.  If not found, a "table pair" is created to perform
a `PULL ONCE` synchronization against the remote server that hosts that table.  

>**NOTE:**
> The setup for that intercluster sync is left on the target server.  If updated information is required from the remote server,
> simply go into the Intercluster management dashboard and run the sync operation again.

There are some restrictions for the intercluster process:
- Only one remote server can be synchronized against a local server; you can't synchronize `test/sales_data` from more than one remote source
- The user accessing the remote server must have `View` access for that account/table, at a minimum.  If the user is unable to list and query that
  table, the synchronization will fail