import re


class Macro:
    """Class to wrap a macro in a PV name as found in BMS GUI files"""

    macroName = None
    macroSection = None
    head = None
    tail = None
    pvName = None
    pvNameSections = None
    nNameSections = -1
    pvRootSections = None
    nRootSections = -1
    macroSectionId = -1
    rootSectionId = -1
    match = False

    def __init__(self, macroName):
        self.macroName = macroName

    def __str__(self):
        """
        Utility method to create string for user friendly printing.
        """
        return 'Macro name %s' % (self.macroName)

    def setPvName(self, pvName):
        """
        Set PV name and from that determine parameters of the name and any
        macros within it

        Args:
            pvName (str): PV name
        """
        self.pvName = pvName
        self.pvNameSections = pvName.split(':')
        self.nNameSections = len(self.pvNameSections)
        self.pvRootSections = self.pvNameSections[0].split('-')
        self.nRootSections = len(self.pvRootSections)
        self.__locateMacro()
        self.getMacroRange()

    def getPvSection(self, sectionId):
        """
        Get a section from the PV name, split by : characters

        Args:
            sectionId (int): the PV name section required
        """
        section = None
        if (
            self.pvNameSections
            and sectionId >= 0
            and sectionId < self.nNameSections
        ):
            section = self.pvNameSections[sectionId]
        return section

    def __locateMacro(self):
        """
        Attempt to locate the macro in the PV name
        
        todo: Check macro only occurs once
        """
        count = 0
        self.macroSectionId = -1
        for i, pvNameSection in enumerate(self.pvNameSections):
            if self.macroName in pvNameSection:
                self.macroSectionId = i
                count += 1
        if count > 1:
            self.macroSectionId = -2
        #
        if self.macroSectionId == 0:
            for i, pvRootSection in enumerate(self.pvRootSections):
                if self.macroName in pvRootSection:
                    self.rootSectionId = i
        #
        if self.macroSectionId >= 0:
            self.macroSection = self.pvNameSections[self.macroSectionId]

    def getMacroRange(self):
        """
        Find the text before and after the macro
        """
        self.head = None
        self.tail = None
        m = re.match(
            r"(?P<head>[a-zA-Z0-9_-]+)\$\([A-Za-z0-9_-]*\)(?P<tail>\w+)",
            self.macroSection,
        )
        if m:
            self.head = m.group('head')
            self.tail = m.group('tail')
        else:
            m = re.match(
                r"(?P<head>[a-zA-Z0-9_-]+)\$\([A-Za-z0-9_-]*\)",
                self.macroSection,
            )
            if m:
                self.head = m.group('head')

    def setMatch(self, match):
        """
        Set whether a match has been found for this macro.

        Args:
            match (bool): whether a match has been found
        """
        self.match = match
