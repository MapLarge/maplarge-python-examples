# Scenario-based examples

This subdirectory contains mini-projects that use the MapLarge Python REST client in order to carry out a typical
local or administrative task.  These utilities have been gathered to show more advanced use cases, as well as bring all 
of the moving parts together.

These utilities are based on common operations related to setting up and administering a MapLarge Server cluster, and 
can be used in both testing and production setups, with appropriate care.

## Included Scenarios

The following sections briefly describe the included scenarios.

### [MapLarge Server Data Setup](setup-data/README.md) 

This script and example is designed to aid a developer in standing up a local docker instance for testing and troubleshooting 
purposes.  In order to carry out the testing correctly, the developer needs a standard set of accounts and basic data, as 
well as specific tables from each of the company's Development, Staging, and Production deployments.