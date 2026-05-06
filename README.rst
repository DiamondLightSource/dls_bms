dls_bms
===========================

A Python module supporting the automation of tasks associated
with the DLS BMS system and its use from EPICS.

The BMS support module implements some automation to support interfacing
to BMS systems via EPICS at DLS. Underlying EPICS BMS at DLS systems are
interfaced via BACnet. The IFM group defines BACnet device names that can
be used to interface to these devices.

Usage
=====

See the full documentation as generated below.

Documentation
=============

To generate the html documentation::

  $ pipenv install --dev
  $ pipenv shell
  $ cd docs
  $ make html

This generates documentation under dls_bms/build/sphinx/html.
