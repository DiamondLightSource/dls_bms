Configuration file bms.ini
==========================

Each BACnet device has a number of objects. The file bms.ini is used for
configuration of how BACnet object properties are converted to EPICS record
names. The format is that of an INI file, initially developed on Windows for
configuration and setup of software applications. The file primarily defines a
list of BACnet objects by id with a set of name value pairs defined for each
to configure how the name conversion is done.

Some examples are::

  [193]
    type = 1
    field_count = 0
    root = SV-BM-CH1-01
  [2098192]
    type = 1
    field_count = 1
    component = true
    root = SV-BM-CHPLT-02
  [2098193]
    type = 2
    [[LI-BM-TUNNL-01]]
      devices = 40, 13, 105, 127
    [[BR01C-BM-TUNNL-01]]
      devices = 41, 14, 108
    [[BR02C-BM-TUNNL-01]]
      devices = 42, 15, 111
    [[BR-BM-CAV-01]]
      devices = 43, 17, 116, 117, 47, 48, 91, 92
    [[BR-BM-AHU-23]]
      devices = 44, 46, 48, 16, 118, 119, 135, 136, 50, 51, 95, 96
  [2100227]
    type = 3
    root_field_range = 1-2
    DHFloors:1stFloor = SV-BM-DHFF-01
    DHFloors:2ndFloor = SV-BM-DHSF-01
    DHFloors:GndFloor = SV-BM-DHGF-01
    DHFloors:TempSens = SV-BM-DHFLR-01
    DHFloors:NorthCFlr = SV-BM-DHFLR-01:NCON:AHU2
    DHFloors:SoutCFlr1 = SV-BM-DHFLR-01:SCON:AHU1
    DHFloors:TrenchHtg = SV-BM-DHFLR-01:TRENCH
    DHFloors:DHConRms = SV-BM-DHCON-01
    DHFloors:AlmBeac = SV-BM-DHFLR-01
    [[duplicates]]
      G53 = last
      G54 = last
      G59 = last

Name value pairs that can be specified via the configuration file:

.. _type:

type
""""

The type of conversion between BACnet object and EPICS PV root names:

  * 1: **Fixed root PV name.**
    All object names are converted to PV names with a root element that is
    the same (see :ref:`root`). A fixed number (see :ref:`field_count`) of
    property name fields are replaced with a single EPICS root name (. 
  * 2: **Specified root PV name.**
    PV root names are specified in the configuration file as sub-sections for
    each BACnet device specifiying this conversion type. Each PV root has an
    associated list of device ids that use that PV root (see :ref:`devices`).
  * 3: **Variable root PV name**
    A set of conversions between sections of the BACnet device name and EPICS
    PV root name are listed as name value pairs for BACnet object specifying
    this conversion type. This covers conversion of a specified number and
    location of fields in the object name. The object name text being converted
    is variable.

    The specified :ref:`root_field_range` may be wider than some of the BACnet
    device name listed for conversion. Each specified device name fragment will
    be searched for each BACnet device name. This will repeated decrementing the
    range end between each search loop to try and find those that are shorter
    than the :ref:`root_field_range`.

.. _root:

root
""""

The root PV name to be used for replacing zero or more BACnet object name
fields.

.. _field_count:

field_count
"""""""""""

The number of fields from the property name that are to be replaced with the
EPICS PV root name. This can be >= 0; when zero the specified root is prepended
to the PV name converted from the full property name.

If root_field_range is specified then field_count need not be specified. The
value of field_count will be determined in the code based on the difference
between the field range.

.. _root_field_range:

root_field_range
""""""""""""""""

The range of fields in the BACnet device name which are to be used and replaced
for creating the EPICS PV root name.

.. _duplicates:

duplicates
""""""""""

Some of the specified BACnet device names have duplicate elements in them that
as a result are translated into the EPICS PV names. A duplicates element can be
added per BACnet object that specifies how to treat these duplcated elements of
the PV name, the **local** duplicates. Within the duplicates element a number of
name value pairs can be created. The name specifies the PV name duplicate as
text and the value specifies how to treat such duplicated text.

A list of duplicates can also be set outside a particular BACnet object, the
**global** duplicates. Duplicates set in this **global** way will be applied to
the determination of ALL PV names.

The set of duplicates checked and applied for each BACnet object is formed by
a combination of the **global** and **local** sets.

Possible values for items in the duplicates list are [first|last|all|exclude].

  * first: remove the first occurence
  * last: remove the last occurence
  * all: remove all occurences
  * exclude : remove the duplicate from the list to be applied

The value exclude ONLY makes sense when defined in a local duplicates list.

.. _id_duplicates:

id_duplicates
"""""""""""""

By default the PV name generation attempts to derive and add a PV location ID
to the local duplicates list. If added this duplicate is set to 'all'
(see :ref:`duplicates`. This is
done by default as duplication of the PV name location, within the derived PV
name, was found to be a common occurence. Making this behaviour a defult
removes the need to specifiy it muliple times. 

Initially the code looks to see if the PV name can be used to derive
a standard ID name, in the form character and 2 digits e.g. I03. It splits
the PV name and attempts to do so from the first element e.g. SV03I from
SV03I-BM-IP2C-01:IO3:CL3ASP. If this can be done the constructed ID name
is added to the local duplicates list.

This behaviour can be disabled for individual BACnet object Ids by
setting the id_duplicates name value pair to 'off'.

.. _component:

component
"""""""""

If turned on leads to removal of all PV root component names from the rest of
the PV name. This is turned on by setting a value of [true|yes|t|1] for the
component name value pair. The component name is taken from the third element
of the PV root e.g. DIPOL from SR26C-BM-DIPOL-01.

.. _devices:

devices
"""""""

When using type 2 conversion (see :ref:`type`) a number of sub-sections are
specified for each BACnet object. These subsections are named using the PV root
a set of devices which are to use that root. The devices name value pair
defines that set of device using the 'inst' column value from the BACnet csv
file.

This key was originally objects. That name was incorrect and has been replaced
with devices. The name objects is deprecated but currently still supported in
the same manner.

.. _default:

default
"""""""

If the code fails to generate a replacement root PV name the value associated
with the default name value pair will be used.
