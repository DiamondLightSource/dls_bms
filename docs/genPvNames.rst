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
      -n, --no_postgres     Don't do any Postgres character substitution
                            (default = False)
      -m, --master_list     Use master list file as input form (default = False)
      -o {2,4,10}, --output_format {2,4,10}
                            Output column format (2|4|10, default = False)
      -r {1..98}, --header_rows {1..98}

Input File Types
----------------

Two input file types are supported IFM and MASTER; IFM is the default and MASTER
can be specified via use of the -m command line option. Both formats are CSV
files commonly saved from Excel spreadsheets.

IFM Format
~~~~~~~~~~

* Default number of header rows in CSV file = 8

  - The number of header rows can be overriden using the -r command line switch

* Column data are as follows (starting at 0):

+---------------+--------+
| Data          | Column |
+===============+========+
| Object ID     | 1      |
+---------------+--------+
| Instance      | 4      |
+---------------+--------+
| BACnet name   | 2      |
+---------------+--------+
+---------------+--------+
| Object type   | 3      |
+---------------+--------+
| Description   | 5      |
+---------------+--------+
| Inactive Text | 14     |
+---------------+--------+
| Active text   | 15     |
+---------------+--------+
| Unit code     | 16     |
+---------------+--------+

Master Format
~~~~~~~~~~~~~

* Number of header rows in CSV file = 1

* Column data are as follows (starting at 0):

+-------------+--------+
| Data        | Column |
+=============+========+
| Object ID   | 0      |
+-------------+--------+
| Instance    | 3      |
+-------------+--------+
| BACnet name | 4      |
+-------------+--------+
| PV name     | 6      |
+-------------+--------+

Documentation
-------------

Documentation exists inline for the code. Formatted html documentation can be
generated from the dls_bms/docs directory. User documentation is also maintained
here in ReST format. To generate/clean the html documentation:::

  $ pipenv shell
  $ cd docs
  $ make html
  ...
  $ make clean

This generates/cleans documentation under dls_bms/build/sphinx/html.
