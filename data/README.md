# Data Sources

## Original Dataset

This project utilizes publicly available ATP tennis datasets compiled and maintained by Jeff Sackmann.

**Original repository:** https://github.com/JeffSackmann/tennis_atp

## Dataset Coverage

- ATP Main Tour matches
- ATP Challenger Tour matches
- ATP qualifying matches
- Years: 2020–2026

## Final Database

| Entity | Records |
|---|---:|
| Players | 2,985 |
| Tournaments | 1,959 |
| Matches | 77,593 |
| Match Statistics | 155,186 |
| **Total Database Records** | **237,723** |

## Data Preparation

The original CSV datasets were processed using Python and imported into a relational MySQL database. Data preparation included:

- Combining annual match datasets
- Identifying and removing duplicate records
- Handling missing values
- Standardizing data types
- Extracting unique players and tournaments
- Establishing primary and foreign key relationships
- Engineering historical performance features for predictive modeling

## Data Availability

Raw datasets are not redistributed in this repository. Users can obtain the original data from the source repository, subject to its licensing terms.

The Python data preparation and import scripts are available in the `python/` directory, and the relational database schema is available in the `sql/` directory.

## Attribution

All original tennis data is credited to Jeff Sackmann. The database implementation, statistical modeling, analytical workflows, and interactive dashboard were developed by Merritt Delk as part of an undergraduate database systems project at Shepherd University.
