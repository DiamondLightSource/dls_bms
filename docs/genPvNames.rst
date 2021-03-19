Generate EPICS PV names
=======================

The Python script genPvNames.py is used to generate EPICS PV names
from a source csv file saved from an IFM Excel spreadsheet.

Usage
-----

::

    usage: genPvNames.py [-h] [-i ID_SELECTED] [-n] [-m] [-o {2,4,10}]
                         [-r {1..98}]
                         csv_filename [master_filename]
    
    positional arguments:
      csv_filename          Name of csv file
      master_filename       Name of master csv file
    
    optional arguments:
      -h, --help            show this help message and exit
      -i ID_SELECTED, --id_selected ID_SELECTED
                            Select a specific BACnet object id to use from file
      -n, --no_postgres     Don't do any Postgres character substitution (default
                            = False)
      -m, --master_list     Use master list file as input form (default = False)
      -o {2,4,10}, --output_format {2,4,10}
                            Output column format (2|4|10, default = False)
      -r {1..98}, --header_rows {1..98}
