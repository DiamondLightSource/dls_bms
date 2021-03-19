"""
Processes XML based GUI files.
Replaces PV names found in certain XML tags.
"""
import argparse
import xml.dom.minidom as md
import sys

#
from dls_bms.bms import (
    replaceRootMacroPvNames,
    replacePvNames,
    readPvConversion,
    replaceMacroPvNames,
)


def parseArgs():
    # Instantiate the parser
    parser = argparse.ArgumentParser()
    # Required positional arguments
    parser.add_argument('infile', help='Input file')
    parser.add_argument('outfile', help='Output file')
    parser.add_argument(
        'confile',
        help='PV name conversion file',
        nargs='?',
        default='pvname_convert.csv',
    )
    args = parser.parse_args()
    return args.infile, args.outfile, args.confile


if __name__ == '__main__':
    #
    infile, outfile, confile = parseArgs()
    readPvConversion(confile)
    file = md.parse(infile)
    #
    replaceMacroPvNames(file, 'pv')
    #
    replaceRootMacroPvNames(file, 'Temp-pv')
    replaceRootMacroPvNames(file, 'pv')
    replaceRootMacroPvNames(file, 'pv_name')
    #
    replacePvNames(file, 'name')
    replacePvNames(file, 'pv')
    replacePvNames(file, 'pv_name')
    #
    fp = open(outfile, 'w')
    fp.write(file.toxml())
    fp.close()
