#!/usr/bin/python

from typing import cast, Dict, Optional, Any
from setup_data_sync.data_loader import DataLoader
import yaml
import sys, getopt

def read_config(cfg_path: str) -> Dict[str, Any]:
    """
    Reads in the config files and parses the contents into a
    dictionary of dictionaries for further use
    """
    config_file = cfg_path
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    return config

def print_opts():
    """
    Prints out the options available to the script
    """
    print('sync_data.py [-c <config_file_path>]')
    print()
    print('Options:')
    print('\t-c,--config\t\tPath to config yaml file with the data requirements.  Default is "setup-sync.yaml"')

def main(argv):
    """
    Main function.  This function does the following items in order:
    - Parses the arguments passed in (if any)
    - Loads up the configuration
    - Creates the data loader (the class that carries out the particular operations)
    - Checks and creates required accounts, if needed
    - Checks and imports tabel data, if needed
    - Checks and synchronizes tables from remote servers, if needed
    """
    cfg_path = 'setup-sync.yaml'
    try:
        opts, args = getopt.getopt(argv, "c:", ["config"])
    except getopt.GetoptError:
        print_opts()
        sys.exit(2)
    for opt, arg in opts:
        if opt == '-h':
            print_opts()
            sys.exit()
        elif opt in ("-c", "--config"):
            cfg_path = arg
    print('Requirements defined in file ', cfg_path)
    cfg = read_config(cfg_path)
    print(f'\tSetup target is {cfg['target']['server']}')
    print()
    print('Setting up data loader...')
    loader = DataLoader(cfg)
    print('Checking required accounts...')
    loader.check_accounts()
    print('Importing required data...')
    loader.check_tables()
    print('Setting up intercluster...')
    loader.check_intercluster()
    print()
    print('Data setup complete.')

if __name__ == "__main__":
   main(sys.argv[1:])