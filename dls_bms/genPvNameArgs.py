class GenPvNameArgs:
  def __init__(self, inputFilename, masterFilename, idSelected, postgresSubs,
               inputFileType, outputFormat, headerRows):
    self.inputFilename = inputFilename
    self.masterFilename = masterFilename
    self.idSelected = idSelected
    self.postgresSubs = postgresSubs
    self.inputFileType = inputFileType
    self.outputFormat = outputFormat
    self.headerRows = headerRows
