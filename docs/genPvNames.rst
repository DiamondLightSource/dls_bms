Generate EPICS PV names
=======================

The Python script genPvNames is used to generate EPICS PV names
from a source csv file saved from an IFM Excel spreadsheet.

Usage
-----

::

    usage: genPvNames [-h] [-i ID_SELECTED] [-n] [-m] [-o {2,4,10}]
                      [-r {1..98}]
                      [-d CONFIG_DIR]
                      input_filename [master_filename]

    positional arguments:
      input_filename        Name input file. May be csv, xls, or xlsx format.
      master_filename       Name of master csv file. Defaults to 'master.csv'

    optional arguments:
      -h, --help            show this help message and exit
      -i ID_SELECTED, --id_selected ID_SELECTED
                            Select a specific BACnet object id to use from file
      -n, --no_postgres     Don't do any Postgres character substitution
                            (default = False)
      -m, --master_list     Use master list file as input form (default = False)
      -o {2,4,10}, --output_format {2,4,10}
                            Output column format (2|4|10, default = 2)
      -r {1..98}, --header_rows {1..98}
                            Input file header rows
      -d CONFIG_DIR, --config_dir CONFIG_DIR
                            Directory containing BMS config files

Input Files
-----------

.. _configure_file_location:

Configuration File Location
^^^^^^^^^^^^^^^^^^^^^^^^^^^

The location of configuration files is by default assumed to be in the current
working directory at the time of running the generator. This can be overridden
in two ways:

* The environment variable DLS_BMS_CONFIG_DIR can be set to define which
  directory the master file is in
* The command line option -d (see above)

input_filename
^^^^^^^^^^^^^^

Filename defining the BACnet device names to be processed. This may be a .csv, .xls, or .xlsx file.

.. _master_file:

master_file
^^^^^^^^^^^

The master CSV file specifies a set of previously defined BACnet devices and
corresponding EPICS PV names. This is used to check whether each automatically
generated PV name is already in active use, with the aim of detecting the
generation of PV names that are **already in use**. PV names are taken from
column 7, starting at 1. Row 1 of the file is assumed to be header defining
the row contents. Current row definitions in the mater file are:

Device, Device description, type, inst, Object BACnet name, Object description, EPICS name

It is optional to define the name of this file on the command line. By default
the file name master.csv is used. Again by default this is assumed to be in the
current working directory when running the generator. To override this the
location of configuration files can be set as in :ref:`configure_file_location`.

.. _input_file_types:

Input File Types
----------------

Two input file types are supported IFM and MASTER; IFM is the default and MASTER
can be specified via use of the -m command line option. Both formats are CSV
files commonly saved from Excel spreadsheets.

IFM Format
----------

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
-------------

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

.. _output_format:

Output Format
-------------

Specifies the columns in the selected output format, (2|4|10). The columns if
each format are as follows:

+--------+-----------------------------------------------------------------------------------------------------+
| Format | Columns                                                                                             |
+========+=====================================================================================================+
| 2      | name, pvName                                                                                        |
+--------+-----------------------------------------------------------------------------------------------------+
| 4      | objectId, name, pvName, existingPvName                                                              |
+--------+-----------------------------------------------------------------------------------------------------+
| 10     | objectId, name, objectType, instance, description, unitCode, None, activeText, inactiveText, pvName |
+--------+-----------------------------------------------------------------------------------------------------+

Output format 10 contains an enhanced set of values derived from input IFM
files. As such it is only valid when using input file type IFM, required to get
access to all the required output data.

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
