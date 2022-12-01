import argparse
import xml.dom.minidom as md

from dls_bms import bms
from dls_bms.bms import (
    checkArgs,
    extractDuplicates,
    generatePvNames,
    getBMSConfig,
    getConfigDir,
    getIniFile,
    getMasterFile,
    loadMasterFilePvs,
    readPvConversion,
    replaceMacroPvNames,
    replacePvNames,
    replaceRootMacroPvNames,
)
from dls_bms.genPvNameArgs import GenPvNameArgs


def parseGenPvNamesArgs():
    # Instantiate the parser
    parser = argparse.ArgumentParser()
    # Required positional arguments
    parser.add_argument(
        "input_filename", help="Name input file. May be csv, xls, or xlsx format."
    )
    # Optional positional arguments
    parser.add_argument(
        "master_filename",
        help="Name of master csv file. Defaults to 'master.csv'",
        nargs="?",
        default=None,
    )
    # Optional arguments
    parser.add_argument(
        "-i",
        "--id_selected",
        default=bms.NONE,
        help="Select a specific BACnet object id to use from file",
    )
    parser.add_argument(
        "-n",
        "--no_postgres",
        action="store_true",
        default=False,
        help="Don't do any Postgres character substitution (default = False)",
    )
    parser.add_argument(
        "-m",
        "--master_list",
        action="store_true",
        default=False,
        help="Use master list file as input form (default = False)",
    )
    parser.add_argument(
        "-o",
        "--output_format",
        default=2,
        type=int,
        choices=[2, 4, 10],
        help="Output column format (2|4|10, default = 2)",
    )
    parser.add_argument(
        "-r",
        "--header_rows",
        default=-1,
        type=int,
        choices=range(1, 99),
        metavar="{1-99}",  # Suppress printing every value from 1 to 99
        help="Input file header rows",
    )
    parser.add_argument(
        "-d",
        "--config_dir",
        default=None,
        type=str,
        help="Directory containing BMS config files",
    )
    args = parser.parse_args()
    inputFileType = bms.IFM_FILE_TYPE
    if args.master_list:
        inputFileType = bms.MASTER_FILE_TYPE
    inputFilename = args.input_filename
    masterFilename = args.master_filename
    postgresSubs = not args.no_postgres
    outputFormat = args.output_format
    checkArgs(inputFileType, outputFormat, inputFilename, masterFilename)
    # Package the arguments
    genPvNameArgs = GenPvNameArgs(
        args.input_filename,
        masterFilename,
        args.id_selected,
        postgresSubs,
        inputFileType,
        outputFormat,
        args.header_rows,
        args.config_dir,
    )
    return genPvNameArgs


def parseGuiProcessArgs():
    # Instantiate the parser
    parser = argparse.ArgumentParser()
    # Required positional arguments
    parser.add_argument("infile", help="Input file")
    parser.add_argument("outfile", help="Output file")
    parser.add_argument(
        "confile",
        help="PV name conversion file",
        nargs="?",
        default="pvname_convert.csv",
    )
    args = parser.parse_args()
    return args.infile, args.outfile, args.confile


def genPvNames(args=None):
    args = parseGenPvNamesArgs()
    configDir = getConfigDir(args)
    iniFile = getIniFile(configDir)
    #
    mainConfig = getBMSConfig(iniFile)
    mainDuplicates = extractDuplicates(mainConfig)
    #
    if args.inputFileType == bms.IFM_FILE_TYPE:
        masterFile = getMasterFile(configDir, args)
        loadMasterFilePvs(masterFile)
    generatePvNames(args, mainConfig, mainDuplicates)


def guiProcess(args=None):
    infile, outfile, confile = parseGuiProcessArgs()
    readPvConversion(confile)
    file = md.parse(infile)
    #
    replaceMacroPvNames(file, "pv")
    #
    replaceRootMacroPvNames(file, "Temp-pv")
    replaceRootMacroPvNames(file, "pv")
    replaceRootMacroPvNames(file, "pv_name")
    #
    replacePvNames(file, "name")
    replacePvNames(file, "pv")
    replacePvNames(file, "pv_name")
    #
    fp = open(outfile, "w")
    fp.write(file.toxml())
    fp.close()
