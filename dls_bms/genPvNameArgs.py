from os import path


class GenPvNameArgs:
    """
    Container class holding the parsed command line arguments.
    """

    def __init__(
        self,
        inputFilename,
        masterFilename,
        idSelected,
        postgresSubs,
        inputFileType,
        outputFormat,
        headerRows,
        configDir=None,
    ):
        self.inputFilename = inputFilename
        self.masterFilename = masterFilename
        self.idSelected = idSelected
        self.postgresSubs = postgresSubs
        self.inputFileType = inputFileType
        self.outputFormat = outputFormat
        self.headerRows = headerRows
        if configDir is None:
            self.configDir = "./"
        else:
            self.configDir = path.join(configDir, "")
