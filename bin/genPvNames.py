"""
Generate EPICS PV names from csv files derived from IFM Excel spreadsheet.
"""
import argparse
import csv
from configobj import ConfigObj
from dls_bms import bms
from dls_bms.bms import (
    getIniFile,
    getMasterFile,
    getConfigDir,
    printError,
    checkArgs,
    getBMSConfig,
    extractTypes,
    extractDuplicates,
    loadMasterFilePvs,
    generatePvNames
)
from dls_bms.genPvNameArgs import GenPvNameArgs


def parseArgs():
    # Instantiate the parser
    parser = argparse.ArgumentParser()
    # Required positional arguments
    parser.add_argument('csv_filename', help='Name of csv file')
    # Optional positional arguments
    parser.add_argument(
        'master_filename',
        help='Name of master csv file',
        nargs='?',
        default=None,
    )
    # Optional arguments
    parser.add_argument(
        '-i',
        '--id_selected',
        default=bms.NONE,
        help='Select a specific BACnet object id to use from file',
    )
    parser.add_argument(
        '-n',
        '--no_postgres',
        action='store_true',
        default=False,
        help='Don\'t do any Postgres character substitution (default = False)',
    )
    parser.add_argument(
        '-m',
        '--master_list',
        action='store_true',
        default=False,
        help='Use master list file as input form (default = False)',
    )
    parser.add_argument(
        '-o',
        '--output_format',
        default=2,
        type=int,
        choices=[2, 4, 10],
        help='Output column format (2|4|10, default = False)',
    )
    parser.add_argument(
        '-r',
        '--header_rows',
        default=-1,
        type=int,
        choices=range(1, 99),
        help='Input file header rows)',
    )
    parser.add_argument(
        '-d',
        '--config_dir',
        default=None,
        type=str,
        help='Directory containing BMS config files'
    )
    args = parser.parse_args()
    inputFileType = bms.IFM_FILE_TYPE
    if args.master_list:
        inputFileType = bms.MASTER_FILE_TYPE
    inputFilename = args.csv_filename
    masterFilename = args.master_filename
    postgresSubs = not args.no_postgres
    outputFormat = args.output_format
    checkArgs(inputFileType, outputFormat, inputFilename, masterFilename)
    # Package the arguments
    genPvNameArgs = GenPvNameArgs(
        args.csv_filename,
        masterFilename,
        args.id_selected,
        postgresSubs,
        inputFileType,
        outputFormat,
        args.header_rows,
        args.config_dir,
    )
    return genPvNameArgs


if __name__ == '__main__':
    #
    args = parseArgs()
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
