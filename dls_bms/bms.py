"""Utility methods to support BMS automation"""
import csv
import re
import string
import sys
from io import StringIO
from os import R_OK, access, getenv
from pathlib import Path

import pandas
from configobj import ConfigObj

from dls_bms.macro import Macro

existing = [
    "SV20I-BM-CR-01:TEMP",
    "SV20I-BM-CR-01:SAT",
    "SV-BM-CHILL-04:ENABLE",
    "SV-BM-CH1-01:BAC:DSP:TEMP:COND:RET",
]
new = [
    "SV20I-BM-IP1C-01:ICR2:INPUTS:CR2RMT",
    "SV20I-BM-IP1C-01:ICR2:INPUTS:CR2SAT",
    "SV-BM-CHILL-01:C4ENA",
    "SV-BM-CH1-01:IO_DSPTCDSIN",
]
macros = ["$(SYS)", "$(CHILL)", "$(PUMPEVE)"]
IFM_FILE_TYPE = 1
MASTER_FILE_TYPE = 2
MAX_LENGTH = 60
NONE = "None"
masterPvNames = []
OBJECT_TYPE = -99
DESCRIPTION = -99
UNIT_CODE = -99
ACTIVE_TEXT = -99
INACTIVE_TEXT = -99
INACTIVE_TEXT_COLUMN = 14
ACTIVE_TEXT_COLUMN = 15
TITLE_ROW = 7

# Permitted character set for PVs
permittedChars = set(string.ascii_uppercase + string.digits + ":" + "-")

#
# The following methods are associated with the automatic BACnet device PV
# name generation.
#


def getConfigDir(args):
    """
    Determine directory containing configuration files e.g. bms.ini.
    Defaults to the current working directory.
    Can be overridden via environment variable DLS_BMS_CONFIG_DIR or
    the -d command line option, in that order.

    Args:
        args (`GenPvNameArgs`): a container holding the command line arguments
    """
    configDir = "./"
    envConfigDir = getenv("DLS_BMS_CONFIG_DIR")
    if envConfigDir is not None:
        configDir = envConfigDir
    if args.configDir is not None:
        configDir = args.configDir
    return configDir


def getIniFile(configDir):
    """
    Determine path to ini file and check that it is useable.

    Args:
        configDir (str): directory for configuration files.

    Returns:
        The ini file name.
    """
    iniFile = configDir + "bms.ini"
    checkFile(iniFile, type="INI file")
    return iniFile


def getMasterFile(configDir, args):
    """
    Determine path to master PV name file and check that it is useable.

    Args:
        configDir (str): directory for configuration files.
        args (`GenPvNameArgs`): a container holding the command line arguments.

    Returns:
        The master csv file name.
    """
    masterFile = "master.csv"
    if args.masterFilename is not None:
        masterFile = args.masterFilename
    masterFile = configDir + masterFile
    checkFile(masterFile, type="Master CSV file")
    return masterFile


def _print(message):
    """
    Local print method. Multiple calls create a CSV record.

    Args:
        message (str): text to be printed.
    """
    print(message, ",", end="", sep="")


def prt(text, ul=False):
    """
    Configured print method, with option to underline

    Args:
        text (str): text to be printed.
        ul (bool): whether to underline, default = False
    """
    ul_on = "\033[4m"
    ul_off = "\033[0m"
    if ul:
        print(ul_on + text + ul_off)
    else:
        print(text)


def printError(message, stop=False):
    """
    Prints message to stderr and optionally exits

    Args:
        message (str): message to be printed
        stop (bool): exit or not, default False
    """
    print(message, file=sys.stderr)
    if stop:
        exit(1)


def checkFile(filename, type=""):
    """
    Check file exists and readable.

    Args:
        filename (str): name of file to be checked
        type (str): type of file, used only for error messages
    """
    if type != "":
        type = type + " "
    if filename is not None:
        if not Path(filename).is_file():
            printError("ERROR: " + type + filename + " does not exist as a file", True)
        if not access(filename, R_OK):
            printError("ERROR: " + type + filename + " is not readable", True)


def checkArgs(inputFileType, outputFormat, inputFilename, masterFilename):
    """
    Perform checks on command line arguments. Currently limited to some
    checks on filenames and invalid combinations of arguments.

    Args:
        inputFileType (int): input CSV file type. See FILE_TYPE definitions
                             e.g. IFM_FILE_TYPE, MASTER_FILE_TYPE
        outputFormat (int): output column format (2|4|10)
        inputFilename (str): name of input CSV file for conversion.
        masterFilename (str): name of master PV name file.

    :todo: replace the hardcoded use of outputFormat = 10
    """
    if inputFileType == MASTER_FILE_TYPE and outputFormat == 10:
        printError("ERROR: invalid format combination", True)
    checkFile(inputFilename)


def getBMSConfig(configFile):
    """
    Load config file into a :ref:`ConfigObj<configobj_top>` object.

    Args:
        configFile: fully specified name of config file.

    Returns:
        A :ref:`ConfigObj<configobj_top>` object or `None`.
    """
    config = None
    try:
        config = ConfigObj(configFile)
    except Exception as e:
        printError("Error: in BMS config file " + configFile)
        printError(e, True)
    return config


def extractIds(config):
    """
    Extract object Ids from a :ref:`ConfigObj<configobj_top>` object.

    Args:
        config: contents of ini file

    Return:
        `List` of object Ids.
    """
    objectIds = []
    for objectId in config.sections:
        if objectId.isnumeric():
            objectIds.append(objectId)
    return objectIds


def extractTypes(config, objectIds):
    """
    Extract object types from a :ref:`ConfigObj<configobj_top>` object.

    Args:
        config: contents of ini file
        objectids (list): list of object ids to get types for

    Return:
        `List` of object types.
    """
    types = []
    for objectId in objectIds:
        types.append(config[objectId]["type"])
    return types


def extractDuplicates(config):
    """
    Extract duplicates from a :ref:`ConfigObj<configobj_top>` object.

    Args:
        config: contents of ini file

    Return:
        `List` of object Ids.
    """
    duplicates = []
    try:
        duplicates = config["duplicates"]
    except KeyError:
        pass
    return duplicates


def checkDuplicates(duplicates, config, objectId):
    """
    Check a BACnet object's local duplicates. Use these to adjust a starting
    set of duplicates; the latter probably being the global set of duplicates.
    If the duplicate already exists its value can be changed. If the duplicate
    already exists, and its local value it set to 'exclude', it will be removed
    from the starting duplicate list.

    Args:
        duplicates (dict): the starting/global set of duplicates
        config: contents of ini file
        objectId (str): the current BACnet object ID

    Returns:
        The duplicates list with any local modifications applied.
    """
    if "duplicates" in config[objectId]:
        newDuplicates = duplicates.copy()
        for duplicate in config[objectId]["duplicates"]:
            if duplicate in newDuplicates:
                newDuplicates.pop(duplicate)
            keep = config[objectId]["duplicates"][duplicate]
            if keep == "exclude":
                pass
            else:
                newDuplicates.update({duplicate: keep})
    else:
        newDuplicates = duplicates
    return newDuplicates


def addIdDuplicate(duplicates, pvName):
    """
    Determine if the PV name can be used to derive a standard ID name, in form
    character and 2 digits e.g. I03. Splits the PV name and attempts to do
    so from the first element e.g. SV03I from SV03I-BM-IP2C-01:IO3:CL3ASP.
    If this can be done add the constructed ID name to the duplicates list.

    For further information see :ref:`bms_ini<id_duplicates>`

    Args:
        duplicates (dict): the starting/global set of duplicates
        pvName (str): the PV name

    Returns:
        The duplicates list with any local modifications applied.
    """
    newDuplicates = duplicates
    elements = pvName.split(":")
    if len(elements) > 0:
        elements = elements[0].split("-")
        if len(elements) > 0 and len(elements[0]) == 5:
            if str.isdigit(elements[0][2:4]) and elements[0][4].isalpha():
                objectId = elements[0][4] + elements[0][2:4]
                newDuplicates = duplicates.copy()
                newDuplicates.update({objectId: "all"})
    return newDuplicates


def removeDuplicates(pvName, duplicates):
    """
    Remove duplicates as specified via ini file in PV names

    Args:
        pvName (str): starting PV name
        duplicates (dict): spcification of duplicates for removal

    Returns:
        pvName with duplicates removed
    """
    for duplicate in duplicates:
        ndup = pvName.count(duplicate)
        if ndup > 0:
            keep = duplicates[duplicate].lower()
            # first = remove first occurrences, keep last
            if keep == "first":
                pvName = pvName.replace(duplicate, "", ndup - 1)
            # last = remove last occurrences, keep first
            elif keep == "last":
                pvName = pvName[::-1].replace(duplicate[::-1], "", ndup - 1)[::-1]
            # all = remove all occurrences
            elif keep == "all":
                pvName = pvName.replace(duplicate, "")
    # Deal with possibility for creating empty elements
    if "::" in pvName:
        pvName = pvName.replace("::", ":")
    return pvName


def getIdType(config, objectId):
    """
    Get BACnet type for an object Id

    Args:
        config : contents of ini file
        objectid (str): the required BACnet object ID

    Returns:
        BACnet type for the object Id
    """
    return config[objectId]["type"]


def getIdRoot(config, objectId):
    """
    Get BACnet root for an object Id

    Args:
        config : contents of ini file
        objectid (str): the required BACnet object ID

    Returns:
        BACnet root for the object Id
    """
    return config[objectId]["root"]


def getSpecifiedRoot(config, objectId, instance):
    """
    Determines the PV root name for a specified device on a BACnet object.
    The mapping between instances/devices and PV root names is specified in
    the ini file (see :ref:`bms_ini<type>` and :ref:`bms_ini<devices>`).
    The use of the objects name value pair is deprecated but kept for now
    (see :ref:`bms_ini<devices>`).

    Args:
        config : contents of ini file
        objectId (str): the required BACnet object ID
        instance (str): the required device instance number

    Returns:
        The mapped PV root name.
    """
    section = ""
    for section in config[objectId].sections:
        try:
            objects = config[objectId][section]["objects"]
        except Exception:
            objects = []
        try:
            devices = config[objectId][section]["devices"]
        except Exception:
            devices = []
        if instance in objects or instance in devices:
            break
    return section


def removeRedundantContent(redundantContent, startingString, start=True):
    """
    Remove one instance of redundant content from a string.

    Args:
        redundantContent (str): the content to be removed
        startingString (str): the initial string
        start (bool): whether to remove content from the start or end of the
                      initial string (default True = start).

    Returns:
        The string with content removed.
    """
    #
    # Potentially remove a single (count=1) redundant portion of a string,
    # ignoring case (flags=re.I)
    #
    pattern = redundantContent
    if start:
        pattern = r"^" + redundantContent
    return re.sub(pattern, "", startingString, count=1, flags=re.I)


def extractComponent(root):
    """
    Extract 'component', the third element, from a PV root name
    e.g. IP2C from SV03I-BM-IP2C-01.

    Args:
        root (str): PV root name

    Returns:
        component or NONE if failure.
    """
    elements = root.split("-")
    component = NONE
    if len(elements) > 2:
        component = elements[2]
    return component


def checkComponentRemoval(config, objectId):
    """
    Determine whether component removal is on or off
    see :ref:`ini file component name value<component>`.

    Args:
        config : contents of ini file
        objectId (str): the required BACnet object ID

    :return: Whether component removal is on (True) or off (False)
    :rtype: bool

    """
    status = False
    try:
        component = config[objectId]["component"]
        status = component.lower() in ("yes", "true", "t", "1")
    except KeyError:
        pass
    return status


def appendToRoot(root, name, config, objectId, fieldCount):
    """
    Construct detailed PV name by appending relevant sections of BACnet
    device name to root.

    Args:
        root (str): PV root name
        name (str): BACnet device name
        config : contents of ini file
        objectId (str): the required BACnet object ID
        fieldCount (int): field count for start of relevant sections of
                          BACnet device name.

    :return: PV name
    :rtype: str
    """
    pvName = root
    elements = name.split("'")
    component = extractComponent(pvName)
    pvName += ":"
    i = fieldCount
    componentRemovalOn = checkComponentRemoval(config, objectId)
    for element in elements[fieldCount:]:
        if i > fieldCount:
            element = removeRedundantContent(elements[i - 1], elements[i])
        if componentRemovalOn:
            element = removeRedundantContent(component, element)
        element = removeRedundantContent("modbus", element)
        element = removeRedundantContent("bap1", element)
        element = removeRedundantContent("bap", element)
        element = removeRedundantContent("bms1", element)
        element = removeRedundantContent("bms", element)
        element = removeRedundantContent("mod1", element)
        element = removeRedundantContent("mod", element)
        element = removeRedundantContent("mbus", element)
        element = removeRedundantContent("inputs", element)
        element = removeRedundantContent("outputs", element)
        element = removeRedundantContent("electmon", element)
        if element != "":
            pvName += element
            pvName += ":"
        i += 1
    pvName = pvName.replace("(", "")  # Remove any parenthesis
    pvName = pvName.replace(")", "")
    pvName = pvName.rstrip(":")       # Remove the trailing colon
    pvName = pvName.replace(".", "-") # Replace any dots
    pvName = pvName.replace("_", "")  # Remove any underscores
    pvName = pvName.upper()           # Make all upper case
    if not set(pvName) <= permittedChars:
        printError("Generated PV name, " + pvName + " contains invalid characters")
    return pvName


def getFieldCount(config, objectId):
    """
    Get field count for BACnet device name from ini file content.

    Args:
        config : contents of ini file
        objectId (str): the required BACnet object ID

    :return: fieldCount
    :rtype: int
    """
    fieldCount = 1
    try:
        fieldCount = int(config[objectId]["field_count"])
    except KeyError:
        pass
    return fieldCount


def getRootFieldRange(config, objectId):
    """
    Get field range for BACnet device name from ini file content.
    Perform some checks to ensure this is specified sensibly.

    Args:
        config : contents of ini file
        objectId (str): the required BACnet object ID

    :return: start field
    :rtype: int
    :return: end field
    :rtype: int
    :return: field count
    :rtype: int
    """
    success = False
    istart = -99
    iend = -99
    icount = 0
    try:
        fields = config[objectId]["root_field_range"].split("-")
        start = fields[0]
        end = fields[0]
        if len(fields) > 1:
            end = fields[1]
            if start.isnumeric() and end.isnumeric():
                istart = int(start)
                iend = int(end)
                icount = iend - istart + 1
                if iend >= istart:
                    success = True
    except (NameError, KeyError):
        pass
    if not success:
        printError(
            "ERROR in field range %s to %s for object %s" % (start, end, objectId),
            True,
        )
    return istart, iend, icount


def assignRootFromName(bacnetName, config, objectId):
    """
    Assign root from BACnet device name, based on values specified via the ini
    file. Search within the field range for a pattern that matches one of the
    BACnet roots. The field range end is decremented, unitl = start, to try
    and identify one of the variable size roots. If we fail to find a matching
    BACnet root then use the specified default.

    Args:
        bacnetName (str): the BACnet device name
        config : contents of ini file
        objectId (str): the required BACnet object ID

    :return: Number of times the field range end has been decremented.
             Zero if search failed and the default was used.
    :rtype: int
    :return: Initial width of field range
    :rtype: int
    :return: PV root name
    :rtype: str
    :return: The BACnet device name root that was matched
    :rtype: str
    """
    trying = True
    decremented = 0
    #
    start, end, icount = getRootFieldRange(config, objectId)
    elements = bacnetName.split("'")
    if len(elements) < end:
        end = len(elements)
    while trying:
        root = NONE
        rootId = ""
        if start > 0 and end > 0:
            try:
                for n in range(start - 1, end):
                    rootId += elements[n] + ":"
                rootId = rootId.rstrip(":")
                if rootId in config[objectId]:
                    root = config[objectId][rootId]
                    trying = False
                else:
                    # We have failed to find a match, use the default
                    if end == start:
                        trying = False
                        root = config[objectId]["default"]
                        # When using the default we will replace the original
                        # specified width of the BACnet name, set decremented 0
                        decremented = 0
                    else:
                        if end < start:
                            trying = False
                        end -= 1
                        decremented += 1
            except (NameError, KeyError):
                pass
    #
    return decremented, icount, root, rootId


def createPvName(instance, name, config, objectId):
    """
    Entry point to conversion of BACnet property name to EPICS PV name.
    Gets conversion type for the device. Uses this to dynamically call the
    relevant conversion method. Conversion methods all need to have the same
    arguments whether they are used or not.

    Args:
        instance (str): BACnet Object id. Whilst used as a string, the
                        content is usually an integer.
        name (str): Object name for conversion
        config (list): Configuration data
        objectId (str): BACnet Device id. Whilst used as a string, the
                        content is usually an integer.
    """
    pvNameTypes = {
        1: fixedRootPvName,
        2: specifiedRootPvName,
        3: variableRootPvName,
    }
    type_ = getIdType(config, objectId)
    pvName = NONE
    try:
        pvName = pvNameTypes[int(type_)](instance, config, name, objectId)
    except ValueError as e:
        printError("PV conversion type " + type_ + " not an integer")
        printError(e, True)
    return pvName


def checkPvNameLength(pvName):
    """
    Check length of PV name doesn't exceed maximum.
    Print message to standard error if any do axceed the maximum.

    Args:
        pvName (str): PV name
    """
    length = len(pvName) + 1
    if length > MAX_LENGTH:
        printError(
            "PV name "
            + pvName
            + " length %d exceeds maximum length %d" % (length, MAX_LENGTH)
        )


def checkUniquePvNames(pvNames):
    """
    Check whether all the determined PV names are unique;
    check that none are repeated. Print any that are not unique
    to standard error.

    Args:
        pvNames (list): list of generated PV names
    """
    nPvNames = len(pvNames)
    seen = set()
    if nPvNames == len(set(pvNames)):
        pass
    else:
        printError("ERROR: not all PV names are unique")
        for pvName in pvNames:
            if pvName not in seen:
                seen.add(pvName)
            else:
                printError("PV name " + pvName + " is duplicated")


def openCsvFile(csvFilename):
    """
    Open CSV file. print message to standard error and exit if get error
    opening the file.

    Args:
        csvFilename (str): CSV file name

    Returns:
        On success a file object representing the opened file
    """
    try:
        csvfile = open(csvFilename, newline="", encoding="latin-1")
    except FileNotFoundError as e:
        printError("CSV file " + csvFilename + " not found")
        printError(e, True)
    return csvfile


def openExcelFile(excelFilename):
    """
    Create an in-memory CSV file from an Excel file. Accepts either .xls or .xlsx
    file format.

    Args:
        excelFilename (str): Excel file name

    Returns:
        On success a file-like object representing the opened file
    """
    data = pandas.read_excel(excelFilename, sheet_name="EDE")
    return StringIO(data.to_csv(None, index=False))


def performPostgresSubstitutions(name):
    """
    Ensure Postgres database compatitbility by substituting certain
    characters, ampersand => &amp and single quote => &apos.

    Args:
        name (str): name string

    :return: Name with characters substituted
    :rtype: str
    """
    name = name.replace("&", "&amp;")
    name = name.replace("'", "&apos;")
    return name


def checkHeaderRow(row, rowNumber):
    """
    Perform checks on header format.
    Currently somewhat limited.
    Print message to standard error and exit on error.

    Args:
        row (list): contents of row from header
        rowNumber (int): corresponding header row number
    """
    headerOk = False
    if rowNumber == TITLE_ROW:
        if (
            "Inactive-Text" in row[INACTIVE_TEXT_COLUMN]
            and "Active-Text" in row[ACTIVE_TEXT_COLUMN]
        ):
            headerOk = True
    else:
        headerOk = True
    if not headerOk:
        printError("ERROR: header failure at row %d" % (rowNumber), True)


def skipHeader(reader, fileType, headerRows=8):
    """
    Skip and check header when reading CSV file.

    Args:
        reader : a reader object from the Python csv module, initially
                 pointing to the start of the file
        fileType (int): input CSV file type
        headerRows (int): number of rows in header; default 8

    Returns:
        A reader object from the Python csv module, pointing to after the
        header.
    """
    if fileType == MASTER_FILE_TYPE:
        headerRows = 1
    elif headerRows < 0:
        headerRows = 8
    for rowNumber in range(headerRows):
        row = reader.__next__()
        checkHeaderRow(row, rowNumber)
    return reader


def extractData(row, filetype):
    """
    Extract column values from CSV file row based on file type,
    see :ref:`input file types<input_file_types>`

    Args:
        row (list): values in row
        filetype (int): file type

    :return: BACnet object id
    :rtype: str
    :return: BACnet object instance
    :rtype: str
    :return: BACnet device name
    :rtype: str
    :return: previously existing PV name
    :rtype: str
    :return: list of BACnet parameter values
    :rtype: list
    """
    data = []
    global OBJECT_TYPE, DESCRIPTION, UNIT_CODE, ACTIVE_TEXT, INACTIVE_TEXT
    if filetype == MASTER_FILE_TYPE:
        objectId = row[0]
        instance = row[3]
        name = row[4]
        existingPvName = row[6]
    elif filetype == IFM_FILE_TYPE:
        objectId = row[1]
        name = row[2]
        objectType = row[3]
        instance = row[4]
        existingPvName = "None"
        OBJECT_TYPE = 0
        data.append(objectType)
        DESCRIPTION = 1
        data.append(row[5])  # description
        UNIT_CODE = 2
        data.append(row[16])  # unit-code
        ACTIVE_TEXT = 3
        data.append(row[15])  # active-text
        INACTIVE_TEXT = 4
        data.append(row[14])  # inactive-text

        # Check no invalid object types - "5" is Binary Value and the "largest"
        # type supported
        if int(objectType) > 5:
            printError(
                f"Invalid object-type value {objectType} for object-name {name}", True
            )

    return objectId, instance, name, existingPvName, data


def outputCsvData(outputFormat, objectId, instance, name, existingPvName, data, pvName):
    """
    Output data in CSV format according to specified format,
    see :ref:`output CSV format<output_format>`. Data sent to standard
    output.

    Args:
        outputFormat (int): output CSV format
        objectId (str): BACnet object id
        instance (str): BACnet object instance
        name (str): BACnet device name
        existingPvName (str): previously existing PV name
        data (list): list of BACnet parameter values
        pvName (str): new PV name
    """
    if outputFormat == 2:
        print(name + "," + pvName)
    elif outputFormat == 4:
        print(objectId + "," + name + "," + pvName + "," + existingPvName)
    elif outputFormat == 10:
        _print(objectId)
        _print(name)
        _print(data[OBJECT_TYPE])
        _print(instance)
        _print(data[DESCRIPTION])
        _print(data[UNIT_CODE])
        _print("None")
        _print(data[ACTIVE_TEXT])
        _print(data[INACTIVE_TEXT])
        print(pvName)


def loadMasterFilePvs(masterFilename):
    """
    Load PV names active from master CSV file,
    see :ref:`master file<master_file>`

    Args:
        masterFilename (str): fully specified name of master CSV file
    """
    if masterFilename is not None:
        csvfile = openCsvFile(masterFilename)
        reader = csv.reader(csvfile, delimiter=",")
        reader = skipHeader(reader, MASTER_FILE_TYPE)
        for row in reader:
            masterPvNames.append(row[6])


def isPvInMaster(pvName):
    """
    Check whether PV name is defined in the master CSV file as already in use.
    Print message to standard error and exit if so.

    Args:
        pvName (str): PV name
    """
    if pvName in masterPvNames:
        printError("Error: PV " + pvName + " already exists in the master file", True)


def generatePvNames(args, config, startingDuplicates):
    """
    Point of entry to generation of PV names.
    Goes through the CSV file and so-ordinates generation of PV names.

    Args:
        args (`GenPvNameArgs`): a container holding the command line arguments
        config : contents of ini file
        startingDuplicates (dict) : starting (e.g. global) duplicates
    """
    fileType = args.inputFileType
    idSelected = args.idSelected
    postgresSubs = args.postgresSubs
    inputFilename = Path(args.inputFilename)
    outputFormat = args.outputFormat

    # Check if input file is .xls or .xlsx
    if inputFilename.suffix.startswith(".xls"):
        csvfile = openExcelFile(inputFilename)
    else:
        csvfile = openCsvFile(inputFilename)

    reader = csv.reader(csvfile, delimiter=",")
    reader = skipHeader(reader, fileType, headerRows=args.headerRows)
    pvNames = []
    for row in reader:
        objectId, instance, name, existingPvName, data = extractData(row, fileType)
        id_duplicates_on = True
        if objectId.isnumeric() and (idSelected == NONE or objectId == idSelected):
            pvName = createPvName(instance, name, config, objectId)
            duplicates = checkDuplicates(startingDuplicates, config, objectId)
            if (
                "id_duplicates" in config[objectId]
                and config[objectId]["id_duplicates"].lower() == "off"
            ):
                id_duplicates_on = False
            if id_duplicates_on:
                duplicates = addIdDuplicate(duplicates, pvName)
            pvName = removeDuplicates(pvName, duplicates)
            checkPvNameLength(pvName)
            pvNames.append(pvName)
            if postgresSubs:
                name = performPostgresSubstitutions(name)
            if fileType == IFM_FILE_TYPE:
                isPvInMaster(pvName)
            outputCsvData(
                outputFormat,
                objectId,
                instance,
                name,
                existingPvName,
                data,
                pvName,
            )
    checkUniquePvNames(pvNames)


def fixedRootPvName(instance, config, name, objectId):
    """
    Fixed root PV name conversion method,
    see :ref:`root name conversion type<type>`.

    Args:
        instance (str): BACnet Object id. Whilst used as a string, the
                        content is usually an integer.
        config (list): Configuration data
        name (str): Object name for conversion
        objectId (str): BACnet Device id. Whilst used as a string, the
                        content is usually an integer.

    :return: PV name
    :rtype: str
    """
    root = getIdRoot(config, objectId)  # Start with the standard root
    fieldCount = getFieldCount(config, objectId)
    pvName = appendToRoot(root, name, config, objectId, fieldCount)
    return pvName


def specifiedRootPvName(instance, config, name, objectId):
    """
    Specified root PV name conversion method,
    see :ref:`root name conversion type<type>`.

    Args:
        instance (str): BACnet Object id. Whilst used as a string, the
                        content is usually an integer.
        config (list): Configuration data
        name (str): Object name for conversion
        objectId (str): BACnet Device id. Whilst used as a string, the
                        content is usually an integer.

    :return: PV name
    :rtype: str
    """
    root = getSpecifiedRoot(config, objectId, instance)
    pvName = appendToRoot(root, name, config, objectId, 1)
    return pvName


def variableRootPvName(instance, config, name, objectId):
    """
    Variable root PV name conversion method,
    see :ref:`root name conversion type<type>`.

    Args:
        instance (str): BACnet Object id. Whilst used as a string, the
                        content is usually an integer.
        config (list): Configuration data
        name (str): Object name for conversion
        objectId (str): BACnet Device id. Whilst used as a string, the
                        content is usually an integer.

    :return: PV name
    :rtype: str
    """
    decremented, fieldCount, root, rootId = assignRootFromName(name, config, objectId)
    if root == NONE:
        printError(
            "ERROR determining PV root for BACnet object ID, name = "
            + objectId
            + " "
            + name,
            True,
        )
    if fieldCount == 0:
        fieldCount = getFieldCount(config, objectId) - decremented
    else:
        fieldCount -= decremented
    pvName = appendToRoot(root, name, config, objectId, fieldCount)
    # The rootId string is effectively replacing the root string
    pvName = removeRedundantContent(rootId + ":", pvName, False)
    return pvName


#
# The following methods are associated with the conversion of existing files
# that contain references to BACnet device PV names. The new automatic PV
# name generation process will have resulted in a mapping between existing
# and new PV names. These methods are part of the process of mapping bewteen
# those in existing files/applications e.g. XML GUi files.
#


def readPvConversion(conversionFile):
    """
    Read file defining conversion between existing and new PV names.
    This conversion for example used in processing XML GUI files.

    Args:
        conversionFile (str): absolute name of conversion file
    """
    print("Reading PV name conversion file:", conversionFile)
    csvfile = openCsvFile(conversionFile)
    reader = csv.reader(csvfile, delimiter=",")
    global existing
    global new
    existing = []
    new = []
    for row in reader:
        existing.append(row[0])
        new.append(row[1])


def replacePvNames(file, tag):
    """
    Replace existing PV names that occur in a specific XML tag with new
    generated PV names. Searches every tag found of the specified type
    for any value of the known existing PV names. If found replaces tag
    value with new generated equivalent.

    Args:
        file : parsed content of XML file
        tag (str) : tag to be searched for
    """
    tags = file.getElementsByTagName(tag)
    for tag in tags:
        for PV in existing:
            try:
                value = tag.firstChild.nodeValue
                if PV in value:
                    index = existing.index(PV)
                    newValue = value.replace(PV, new[index])
                    tag.firstChild.replaceWholeText(newValue)
            except (ValueError, AttributeError):
                pass


def locateMacroSection(pvName):
    """
    Locate section of PV name containing use of a macro.
    Split the PV name and find which part has a macro.
    Macro currently assumed to be in the first/root section of the PV name.

    Args:
        pvName (str): PV name

    :return: the matched PV name section containing a macro
    :rtype: str
    """
    macroSection = None
    sections = pvName.split(":")
    sections = sections[0].split("-")
    for section in sections:
        if "$" in section:
            macroSection = section
            break
    #
    return macroSection


def getMacroRange(macroSection):
    """
    Find text before and after the macro in the section of a PV name
    possibly containing use of a macro.

    Args:
        macroSection (str): the PV section that may contain a macro

    :return: Text before the macro, or None
    :rtype: str
    :return: Text after the macro, or None
    :rtype: str
    """
    head = None
    tail = None
    m = re.match(r"(?P<head>\w+)\$\([A-Za-z0-9_-]*\)(?P<tail>\w+)", macroSection)
    if m:
        head = m.group("head")
        tail = m.group("tail")
    else:
        m = re.match(r"(?P<head>\w+)\$\([A-Za-z0-9_-]*\)", macroSection)
        if m:
            head = m.group("head")
        else:
            m = re.match(r"\$\([A-Za-z0-9_-]*\)(?P<tail>\w+)", macroSection)
            if m:
                tail = m.group("tail")
    return head, tail


def findRootMacroContext(pvName, head, tail):
    """
    Based on head and tail from a macro determination find possible
    context in the root of a PV name that doesn't contain a macro.

    Args:
        pvName (str): PV name
        head (str): text before macro or None
        tail (str): text after macro or None

    :return: Number of times text before macro found
    :rtype: int
    :return: Number of times text after macro found
    :rtype: int
    :return: Index of root section text before macro last found at
    :rtype: int
    :return: Index of root section text after macro last found at
    :rtype: int
    """
    pvns = pvName.split(":")
    pvns = pvns[0].split("-")
    nstart = 0
    nend = 0
    istart = -1
    iend = -1
    for ipvn, pvn in enumerate(pvns):
        if head is not None and pvn.startswith(head):
            nstart += 1
            istart = ipvn
        if tail is not None and pvn.endswith(tail):
            nend += 1
            iend = ipvn
    return nstart, nend, istart, iend


def findMacroContext(pvName, macro):
    """
    Based on head and tail from a macro determination find possible context in
    a PV name that doesn't contain a macro.
    Looks for matching head **and** tail within the relevant section of the
    PV name.

    Args:
        pvName (str):
        macro : a `Macro` object

    :return: number of times head found
    :rtype: int
    :return: number of times tail found
    :rtype: int
    """
    pvns = pvName.split(":")
    nstart = 0
    nend = 0
    # Is the macro section within this PV name?
    if macro.macroSectionId < len(pvns):
        # Extract the section
        section = pvns[macro.macroSectionId]
        # Is the macro head present?
        if macro.head is not None and section.startswith(macro.head):
            nstart += 1
            # Is the macro tail also present?
            if macro.tail is not None and section.endswith(macro.tail):
                nend += 1
    return nstart, nend


def checkSuccess(nstart, nend, istart, iend):
    """
    Based on results of macro context search e.g. from findRootMacroContext
    check some success criterion for that search.

    Args:
        nstart (int): Number of times text before macro found
        nend (int): Number of times text after macro found
        istart (int): Index of root section text before macro last found at
        iend (int): Index of root section text after macro last found at

    :return: Result of check on success criterion
    :rtype: bool

    :todo: Re-visit condition for to at least find are start or end. Would
           a standalone macro be ok?
    """
    success = True
    # The macro context should only be found once
    if nstart > 1 or nend > 1:
        success = False
    # There needs to be some context, at least a start or end
    if nstart == 0 and nend == 0:
        success = False
    # If we find a start and end they should be in the same section
    if istart > -1 and iend > -1:
        if istart != iend:
            success = False
    return success


def checkWiderRootMacroContext(pvName, existing, istart):
    """
    Check whether a PV name containing a macro could be expanded to
    match an existing PV name.
    Replaces the macro field with the corresponding field in the existing
    PV name and checks for a match.

    Args:
        pvName (str): PV name containing macro
        existing (str): an existing PV name
        istart (int): the root field in the PV name containing a macro

    :return: Whether a match is found
    :rtype: bool
    """
    match = False
    #
    pvns = pvName.split(":")
    pvnRoot = pvns[0]
    pvnrs = pvnRoot.split("-")
    #
    pves = existing.split(":")
    pveRoot = pves[0]
    pvers = pveRoot.split("-")
    #
    pvnrs[istart] = pvers[istart]
    pvnRoot = "-".join(pvnrs)
    pvns[0] = pvnRoot
    pvName = ":".join(pvns)
    #
    if pvName == existing:
        match = True
    #
    return match


def getMacro(macroSection):
    """
    Get the macro from a string believed to contain one.

    Args:
        macroSection (str): macro containing string

    :return: The macro
    :rtype: str
    """
    macro = None
    start = macroSection.find("$")
    end = macroSection.find(")", start)
    if start > 0 and end > 0 and end > start:
        macro = macroSection[start : end + 1]
    return macro


def applyMacro(pvName, macro, head, tail, istart):
    """
    Replace part of a PV name with the use of a macro.

    Args:
        pvName (str): PV name for macro replacement
        macro (str): macro to be inserted in PV name
        head (str): text to go before macro
        tail (str): text to go after macro
        istart (int): field in root of PV name to take macro

    :return: PV name with macro
    :rtype: str
    """
    pvns = pvName.split(":")
    root_sections = pvns[0].split("-")
    new = ""
    for i, root_section in enumerate(root_sections):
        if i == istart:
            if head is not None:
                new += head
            new += macro
            if tail is not None:
                new += tail
        else:
            new += root_section
        new += "-"
    new = new[0 : len(new) - 1]
    for i in range(1, len(pvns)):
        new += ":"
        new += pvns[i]
    return new


def generateMacroPvName(pvName, newPvName):
    """
    Co-ordinate process of applying a macro found in one PV name to another
    PV name found suitable for application of the macro.

    Args:
        pvName (str): a PV name, assumed to contain a macro, which has been
                      found to fit one to be replaced by a new form
        newPvName: a new PV name, corresponding to the one to be replaced,
                   requiring the addition of a macro as in pvName

    :return: New PV name with macro aaplied
    :rtype: str
    """
    newPvMacroName = None
    try:
        macroSection = locateMacroSection(pvName)
        if macroSection is not None:
            head, tail = getMacroRange(macroSection)
            # Can macro context be found in the new PVName
            nstart, nend, istart, iend = findRootMacroContext(newPvName, head, tail)
            success = checkSuccess(nstart, nend, istart, iend)
            if success:
                macro = getMacro(macroSection)
                newPvMacroName = applyMacro(newPvName, macro, head, tail, istart)
                # printError('Applying macro from\n%s\nto\n%s\ngives\n%s' %
                # (pvName, newPvName, newPvMacroName))
            else:
                printError(
                    "ERROR: finding macro range, %d %d %d %d"
                    % (nstart, nend, istart, iend)
                )
        else:
            printError("ERROR: macro section not found in %s" % (pvName))
    except AssertionError as e:
        print(e)
    #
    return newPvMacroName


def checkExisting(pvName):
    """
    Check list of existing PVs for macro, and context, found in PV name

    Args:
        pvName (str): initial PV name to search for macro

    :return: whether macro and context has been matched in the PV name
    :rtype: bool
    :return: location of match in existing PV list
    :rtype: int
    """
    matched = False
    match = -1
    matchCount = 0
    #
    macroSection = locateMacroSection(pvName)
    if macroSection is not None:
        head, tail = getMacroRange(macroSection)
        for i, pv in enumerate(existing):
            nstart, nend, istart, iend = findRootMacroContext(pv, head, tail)
            success = checkSuccess(nstart, nend, istart, iend)
            if success:
                if checkWiderRootMacroContext(pvName, pv, istart):
                    matchCount += 1
                    match = i
        if matchCount > 0:
            matched = True
    return matched, match


def itIsPvName(value):
    """
    Check if string is a valid PV name.

    Args:
        value (str): possible PV name

    :return: Whether passes validity tests
    :rtype: bool

    :todo: validity test need improving
    """
    charSet = [":", "-"]
    return True in [c in value for c in charSet]


def forwardSearch(value, index, end):
    """
    Search a string for certain characters. The search covers a region of the
    string from a given point to the end of the string e.g. going forward in
    the string. The position of the character found closest to the search start
    point is returned, or the end of the string.

    Args:
        value (str): string to be searched
        index (int): index to start point for search
        end (int): index to end of string

    :return: index to character or end of string
    :return: int
    """
    indices = []
    indices.append(value.find(" ", index, end) - 1)
    indices.append(value.find("\n", index, end))
    indices.append(value.find("\r", index, end))
    indices = [index for index in indices if index >= 0]
    n = len(indices)
    if n > 0:
        indices = sorted(indices)
        index = indices[0]
    else:
        index = end
    return index


def backwardSearch(value, index, end):
    """
    Search a string for certain characters. The search covers a region of the
    string from a given point to the beginning of the string e.g. going
    backward in the string. The position of the character found closest to the
    search start point is returned, or the beginning of the string i.e. 0.

    Args:
        value (str): string to be searched
        index (int): index to start point for search
        end (int): index to end of string

    :return: index to character or beginning of string i.e. 0
    :return: int
    """
    indices = []
    indices.append(value.rfind(" ", 0, index) + 1)
    indices.append(value.rfind("\n", 0, index))
    indices.append(value.rfind("\r", 0, index))
    indices = [index for index in indices if index >= 0]
    n = len(indices)
    if n > 0:
        indices = sorted(indices)
        index = indices[n - 1]
    else:
        index = 0
    return index


def matchPvName(value, macro):
    """
    Look for macro in passed string. If macro found in what looks like a
    PV name go on to check if the macro is found in any PV names in the list
    of existing PV names.

    Args:
        value (str): string to search
        macro (str): macro to look for

    :return: PV name containing macro
    :rtype: str
    :return: Whether macro and context is matched in existing PV name list
    :rtype: bool
    :return: Location of match in existing PV name list
    :rtype: int
    """
    pvName = None
    matched = False
    match = -1
    value = value.upper()
    macro = macro.upper()
    # Count occurences of macro in value
    n = value.count(macro)
    start = 0
    end = len(value)
    for i in range(n):
        index = value.find(macro, start, end)
        start = index + len(macro)
        index1 = backwardSearch(value, index, end)
        index2 = forwardSearch(value, index, end)
        if index1 != -1 and index2 != -1:
            pvName = value[index1:index2]
            if itIsPvName(pvName):
                # Found a PV with macro(s)
                matched, match = checkExisting(pvName)
    return pvName, matched, match


def extractPvName(value, macro):
    """
    Extract PV containing macro from string; return and set in the passed macro
    object.

    Args:
        value (str): string containing a macro
        macro : a `Macro` object

    :return: The PV name
    :rtype: str
    """
    pvName = None
    vu = value.upper()
    mu = macro.macroName.upper()
    n = vu.count(mu)
    start = 0
    end = len(vu)
    for i in range(n):
        index = vu.find(mu, start, end)
        start = index + len(mu)
        index1 = backwardSearch(vu, index, end)
        index2 = forwardSearch(vu, index, end)
        if index1 != -1 and index2 != -1:
            # Should probably check if it matches some definition of a PV name
            pvName = value[index1:index2]
    macro.setPvName(pvName)
    return pvName


def isMacroUsed(value):
    """
    Check if any of list of macros defined in module are contained in a string

    Args:
        value (str): string to check

    :return: Whether macro(s) found
    :rtype: bool
    :return: First macro found
    :rtype: str

    :todo: ONLY returns the first macro found
    """
    status = False
    for macro in macros:
        if macro.upper() in value.upper():
            status = True
            break
    return status, macro


def areMacrosUsed(value):
    """
    Check if any of list of macros defined in module are contained in string

    Args:
        value (str): string to check

    :return: List of macros found, as `Macro` objects
    :rtype: list
    """
    macrosInUse = []
    for macro in macros:
        if macro.upper() in value.upper():
            m = Macro(macro)
            macrosInUse.append(m)
    return macrosInUse


def checkPvNamesMatch(macros):
    """
    Check that all the macros relate to one pv name.
    Work in progress, currently just returns True.

    Args:
        macros: list of macros, as `Macro` objects

    :return: Whether all macros relate to one PV name
    :rtype: bool

    :todo: Implement check that all the macros relate to one pv name
    """
    match = False
    # n = len(macros)
    # pvName = macros[0].pvName
    match = True
    return match


def macrosMatch(macros):
    """
    Count how many macros in list have been found to match.

    Args:
        macros: list of macros, as `Macro` objects

    :return: Match count
    :rtype: int
    """
    count = 0
    for macro in macros:
        if macro.match:
            count += 1
    return count


def searchPvNames(macros):
    """
    Check if any of list of the macros defined in this module can have their
    context matched in the list of existing PVs.
    Generate a new PV name if so.

    :todo: This is incomplete work. The only result currently is a print
           on standard output. The GUI file output isn't changed.

    :todo: There clearly should be some difference between the two case in the
           macro.macroSectionId test. My guess is that the first one should use
           findRootMacroContext rather than findMacroContext.
    """
    for i, existingPv in enumerate(existing):
        eSections = existingPv.split(":")
        nSections = len(eSections)
        for macro in macros:
            macro.setMatch(False)
        for macro in macros:
            # macroSectionId = macro.macroSectionId
            if macro.macroSectionId < nSections:
                # eSection = eSections[macro.macroSectionId]
                if macro.macroSectionId == 0:
                    nstart, nend = findMacroContext(existingPv, macro)
                    if nstart == 1 or nend == 1:
                        macro.setMatch(True)
                else:
                    nstart, nend = findMacroContext(existingPv, macro)
                    if nstart == 1 or nend == 1:
                        macro.setMatch(True)
        if macrosMatch(macros) > 0:
            newPvName = generateNewPvName(macros[0].pvName, existingPv, macros)
            if newPvName == existingPv:
                print(
                    "Match Found: %s from %s vs %s"
                    % (newPvName, macros[0].pvName, existingPv)
                )


def generateNewPvName(pvName, existingPv, macros):
    """
    Take macro and its context in a PV name and apply it to another existing
    PV name to generate a version of that existing PV name using the macro.

    Args:
        pvName (str): PV name containing matched macros
        existingPv (str): Name from list of existing PVs for possible replacement
        macros : List of macros, as `Macro` objects, which may have been
                 matched in pvName

    :return: New PV name using macro
    :rtype: str
    """
    nameSections = pvName.split(":")
    rootSections = nameSections[0].split("-")
    existingNameSections = existingPv.split(":")
    existingRootSections = existingNameSections[0].split("-")
    for macro in macros:
        if macro.match:
            if macro.rootSectionId >= 0:
                rootSections[macro.rootSectionId] = existingRootSections[
                    macro.rootSectionId
                ]
            else:
                nameSections[macro.macroSectionId] = existingNameSections[
                    macro.macroSectionId
                ]
    nameSections[0] = "-".join(rootSections)
    newPvName = ":".join(nameSections)
    return newPvName


def replaceRootMacroPvNames(file, tag):
    """
    Replace existing PV with new form, containing a root macro, integrating
    the use of macro from the existing form. Apply only for specified XML tag
    type.

    Args:
        file: Minidom document for writing the XML conversion
        tag (str): XML tag

    todo: One of the last works in development.
          This should be re-visited, checked, tested etc
    """
    tags = file.getElementsByTagName(tag)
    for tag in tags:
        try:
            value = tag.firstChild.nodeValue
            status, macro = isMacroUsed(value)
            if status:
                pvName, matched, match = matchPvName(value, macro)
                if matched:
                    newPvName = generateMacroPvName(pvName, new[match])
                    newValue = value.replace(pvName, newPvName)
                    tag.firstChild.replaceWholeText(newValue)
        except (ValueError, AttributeError):
            pass


def replaceMacroPvNames(file, tag):
    """
    Replace existing PV with new form integrating the use of macro from the
    existing form. Apply only for specified XML tag type.

    Args:
        file: Minidom document for writing the XML conversion
        tag (str): XML tag

    todo: One of the last works in development.
          This needs to be developed, checked, tested etc

    todo: This doesn't change the XML output as yet
    """
    tags = file.getElementsByTagName(tag)
    for tag in tags:
        try:
            value = tag.firstChild.nodeValue
            prt("New Tag => %s" % (value), True)
            macrosInUse = areMacrosUsed(value)
            if macrosInUse:
                print(*macrosInUse, sep="\n")
                for macro in macrosInUse:
                    prt(
                        "Locating macro %s in tag value %s" % (macro.macroName, value),
                        True,
                    )
                    # pvName = extractPvName(value, macro)
                    prt(
                        "Macro at field %d in pvName %s"
                        % (macro.macroSectionId, macro.pvName)
                    )
                if checkPvNamesMatch(macrosInUse):
                    searchPvNames(macrosInUse)
                else:
                    printError("PV names for macros don't match")
        except (ValueError, AttributeError):
            pass
