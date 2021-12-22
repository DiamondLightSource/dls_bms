Introduction to BMS support module
==================================

The BMS support module implements automation to support interfacing
to BMS systems via EPICS at DLS. Underlying EPICS BMS at DLS systems are
interfaced via BACnet (Building Automation and Control network). The
IFM group defines BACnet device names that can be used to interface to
these devices.

Each BACnet device contains Objects. BACnet object types map on to EPICS
record types e.g. BACnet Analog Input to EPICS ai. Each BACnet object has
a set of properties. BACnet properties map on to EPICS record fields
e.g. BACnet property description to EPICS record field DESC.
::

  BACnet Device (or Controller) <=> EPICS IOC
   - Each has what should be a unique Device ID number e.g 2100227
  BACnet Object <=> EPICS Record
   - Each has what should be a unique name e.g. DHFloors'TempSens'FFlrTS'155RAQ
   - Elements, or fields, of property names are separated by single quotes.
   - The support module converts BACnet object names to EPICS record names
     e.g. SV-BM-DHFLR-01:FFLRTS:155RAQ
   - BACnet Objects correspond to some device parameter e.g. 1st Floor Room 1.55
     Air Quality Sensor
  BACnet Object Property <=> EPICS Record Field

IFM maintain and support CSV files that define the BACnet definitions e.g.::

  DHFloors'TempSens'FFlrTS'155RAQ,2100227,DHFloors'TempSens'FFlrTS'155RAQ,0,218,1st Floor Room 1.55 Air Quality Sensor,,0,2000,N,,,,,,,96,ppm,,1,

The main automation task of the BMS support module is the
conversion of BACnet Object property names into EPICS Record Field names.
Some further examples are as follows:

+---------------+----------------------------------+-------------------------------------+
| BACnet device + BACnet Object Property           | EPICS Record Name                   |
+===============+==================================+=====================================+
| 193           + IO_DspTCdsOut                    + SV-BM-CH1-01:BAC:DSP:TEMP:COND:FLOW |
+---------------+----------------------------------+-------------------------------------+
| 2098192       + CHMCC2'RAWCoolW'RAWP2526'RAWP25E + SV-BM-CHPLT-02:RAW:P25:ENABLE       |
+---------------+----------------------------------+-------------------------------------+
| 2100227       + DHFloors'1stFloor'FFNZ1ST        + SV-BM-DHFF-01:NZ1:TEMP              |
+---------------+----------------------------------+-------------------------------------+

For further details on how to configure the name conversion process see :doc:`bms_ini`
