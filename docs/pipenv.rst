Use of pipenv
=============

There is much online documentation regarding pipenv and its use. The following
is minimal and meant only to record useful experience gained in the process
of developing this module.

Pipenv is a tool that aims to bring the best of packaging worlds to the
Python world. It automatically creates and manages a virtualenv for projects,
as well as adds/removes packages from your Pipfile as you install/uninstall
packages. It also generates the ever-important Pipfile.lock, which is used to
produce deterministic builds.

virtualenv is a tool for creating isolated Python environments containing
their own copy of python, pip, and their own place to keep libraries installed
from PyPI. It's designed to allow you to work on multiple projects with
different dependencies at the same time on the same machine.

The support module's top level file Pipfile defines any required dependencies.
Based on that pipenv is used to generate the Pipfile.lock file, which declares
all dependencies of the project and current hashes for the downloaded files.
This ensures repeatable and deterministic builds. Currently the project is not
specifying pacakge version requirements, however Pipfile could be used to do so
if required.

Commands::

  Install develop and default packages from Pipfile
  Only required when initially setting up or the Pipfile changes
  $ pipenv install --dev
  Create and/or update a Pipfile.lock file
  $ pipenv lock
  Activate the virtual environment
  $ pipenv shell
  Exit the virtual environment
  $ exit
  Or
  $ ^D

Usage::

  $ pwd
  /home/shk78/dls_bms
  $ pipenv lock
  Locking [dev-packages] dependencies...
  Building requirements...
  Resolving dependencies...
  ✔ Success! 
  Locking [packages] dependencies...
  Building requirements...
  Resolving dependencies...
  ✔ Success! 
  Updated Pipfile.lock (efe17a)!
