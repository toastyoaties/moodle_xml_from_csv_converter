import csv
import string

ALLOWED_EXTENSIONS = {'csv'}

def allowed_file(filename):
	warning = "none"
	if '.' not in filename or filename.rsplit('.', 1)[1].lower() not in ALLOWED_EXTENSIONS:
		warning = "Only .csv files are allowed."

	return warning

def is_text_file(requestfile):
	warning = "none"

	try:
		file_contents = requestfile.read()
		requestfile.seek(0) # Reset pointer after read

		# Check for null bytes (indicative of binary file)
		if b'\x00' in file_contents:
			warning = "Uploaded CSV must be a text file, not a binary file."
	except Exception:
		warning = "Uploaded CSV must be a text file, not a binary file."

	return warning

def checkValidity(file):
	warning = "none"

	requiredFirstRow = ["Question","Answer 1","Answer 2","Answer 3","Answer 4","Answer 5","Answer 6","Answer 7","Correct Answer","EO","Feedback"]

	csvfile = str(file.read().decode('utf-8')).splitlines() # .splitlines() will turn the single string into an iterable of strings
	file.seek(0) # Reset pointer after read
	rowReader = csv.reader(csvfile, delimiter=',')
	headers = next(rowReader)
	if not headers == requiredFirstRow:
		warning = "Error: Designated CSV does not have the required header format.\n"
		warning += "Required format:\n"
		warning += "\tQuestion,Answer 1,Answer 2,Answer 3,Answer 4,Answer 5,Answer 6,Answer 7,Correct Answer,EO,Feedback"
	return warning

def importRows(file):
	importedRowDicts = []

	csvfile = str(file.read().decode('utf-8')).splitlines()
	file.seek(0) # Reset pointer after read
	rowReader = csv.DictReader(csvfile)
	for row in rowReader:
		importedRowDicts.append(row)

	return importedRowDicts

def checkCompleteness(rowDicts):
	warning = "none"

	for row in rowDicts:
		if row['Question'] == '' or row['Answer 1'] == '' or row['Answer 2'] == '' or row['Correct Answer'] == '' or row['EO'] == '':
			warning = "Error: Snagged on invalid question:\n\n"
			warning += f"\tQuestion Text: { row['Question'] }\n"
			warning += f"\tAnswer 1: { row['Answer 1'] }\n"
			warning += f"\tAnswer 2: { row['Answer 2'] }\n"
			warning += f"\tCorrect Answer: { row['Correct Answer'] }\n\n"
			warning += "Please ensure all of the following are defined in the input CSV:\n"
			warning += "\tQuestion Text\n"
			warning += "\tAt least 2 answers\n"
			warning += "\tCorrect Answer\n"
			warning += "\tEO\n"
			break

	return warning

def checkCorrectAnswers(rowDicts):
	warning = "none"

	for row in rowDicts:
		if (not all(ch in string.digits or ch == ',' for ch in row['Correct Answer'])) or (not all(int(num) > 0 and int(num) < 8 for num in row['Correct Answer'].split(','))) or (not len(row['Correct Answer'].split(',')) <= 7):
			warning = "Error: Snagged on invalid question:\n\n"
			warning += f"\tQuestion Text: { row['Question'] }\n"
			warning += f"\tAnswer 1: { row['Answer 1'] }\n"
			warning += f"\tAnswer 2: { row['Answer 2'] }\n"
			warning += f"\tCorrect Answer: { row['Correct Answer'] }\n\n"
			warning += "Please ensure that Correct Answer only includes commas and ints between 0 and 8 (exclusive).\n"
			warning += "Please also ensure that no more than seven answers are listed as correct.\n"

	return warning

def getAnswerValue(num):
	# Thanks to checkCorrectAnswers(), we can assume there will be no input less than 1 or greater than 7.
	answerValue = ""
	if num == 1:
		answerValue = "100"
	elif num == 2:
		answerValue = "50"
	elif num == 3:
		answerValue = "33.33333"
	elif num == 4:
		answerValue = "25"
	elif num == 5:
		answerValue = "20"
	elif num == 6:
		answerValue = "16.66667"
	else:
		answerValue = "14.28571"

	return answerValue

def generateTagTag(tagString):
	tag = "\t\t\t<tag>\n"
	tag += "\t\t\t\t<text>"
	tag += str(tagString) # Casting just in case a non-string got appended to the input list.
	tag += "</text>\n"
	tag += "\t\t\t</tag>\n"
	return tag

def generateXML(rowDicts, category):
	categorytext = ""
	# ^ categorytext was part of the original spec, but never used.
	# I'm including it here as a blank string just in case someone in the future wants to start using it for real.

	headTag = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"

	quizOpeningTag = "<quiz>\n"

	quizClosingTag = "</quiz>"

	categoryTags = (
		"\t<question type=\"category\">\n"
		"\t\t<category>\n"
		f"\t\t\t<text>$course$/top/Default for { category }</text>\n"
		"\t\t</category>\n"
		"\t\t<info format=\"moodle_auto_format\">\n"
		f"\t\t\t<text>{ categorytext }</text>\n"
		"\t\t</info>\n"
		"\t</question>\n"
	)

	questionTags = ""
	for row in rowDicts:
		answerList = [int(num) for num in set(row['Correct Answer'].split(','))]

		questionOpeningTag = "\t<question type=\"multichoice\">\n"
		settingsTags = (
			"\t\t<name>\n" # The EO column is converted into the question name
			f"\t\t\t<text>{ row['EO'] }</text>\n"
			"\t\t</name>\n"
			"\t\t<questiontext format=\"html\">\n"
			f"\t\t\t<text><![CDATA[<p>{ row['Question'] }</p>]]></text>\n"
			"\t\t</questiontext>\n"
			"\t\t<generalfeedback format=\"html\">\n"
			f"\t\t\t<text>{ '<![CDATA[<p>' + row['Feedback'] + '</p>]]>' if not row['Feedback'] == '' else ''}</text>\n"
			"\t\t</generalfeedback>\n"
			"\t\t<defaultgrade>1.0000000</defaultgrade>\n"
			"\t\t<penalty>0.3333333</penalty>\n"
			"\t\t<hidden>0</hidden>\n"
			"\t\t<idnumber></idnumber>\n"
			f"\t\t<single>{ 'true' if len(answerList) == 1 else 'false' }</single>\n"
			"\t\t<shuffleanswers>true</shuffleanswers>\n"
			"\t\t<answernumbering>abc</answernumbering>\n"
			"\t\t<correctfeedback format=\"html\">\n"
			"\t\t\t<text>Your answer is correct.</text>\n"
			"\t\t</correctfeedback>\n"
			"\t\t<partiallycorrectfeedback format=\"html\">\n"
			"\t\t\t<text>Your answer is partially correct.</text>\n"
			"\t\t</partiallycorrectfeedback>\n"
			"\t\t<incorrectfeedback format=\"html\">\n"
			"\t\t\t<text>Your answer is incorrect.</text>\n"
			"\t\t</incorrectfeedback>\n"
		)

		answerTags = ""
		for i in range(1,8):
			rightAnswerValue = getAnswerValue(len(answerList))
			# Assemble answerOpeningTag in parts
			answerOpeningTagPart1 = "\t\t<answer "
			answerTagFractionAttribute = "fraction=\""
			if i in answerList:
				answerTagFractionAttribute += rightAnswerValue + "\""
			else:
				answerTagFractionAttribute += "0\""
			answerOpeningTagPart2 = " format=\"html\">\n"
			answerOpeningTag = answerOpeningTagPart1 + answerTagFractionAttribute + answerOpeningTagPart2

			answerKeyName = 'Answer ' + str(i)
			answerText = f"\t\t\t<text>{ '<![CDATA[<p>' + row[answerKeyName] + '</p>]]>' if not row[answerKeyName] == '' else ''}</text>\n"
			# There are currently no columns for providing feedback for individual answers,
			# but if any are ever added, this is the block of code you would alter to include them.
			answerFeedbackOpeningTag = "\t\t\t<feedback format=\"html\">\n"
			answerFeedbackText = "\t\t\t\t<text></text>\n"
			answerFeedbackClosingTag = "\t\t\t</feedback>\n"
			answerFeedback = answerFeedbackOpeningTag + answerFeedbackText + answerFeedbackClosingTag

			answerClosingTag = "\t\t</answer>\n"

			answerTag = answerOpeningTag + answerText + answerFeedback + answerClosingTag

			answerTags += answerTag

		# Regarding what Moodle calls tags in the question editor:
		# Currently, the only tag being added is the Exam Objective.
		# In the original GUI for the C# version of this program,
		# there were two other user-defined sets of tags.
		# If those are to be re-incorporated, this is the block of code you would edit
		# by adding them to the pool of tags to be fed into the tag-generator.
		tagTags = "\t\t<tags>\n"
		for tag in row['Tags']:
			tagTags += generateTagTag(tag)
		tagTags += "\t\t</tags>\n"

		questionClosingTag = "\t\t</question>\n"

		questionTag = ""
		questionTag += questionOpeningTag
		questionTag += settingsTags
		questionTag += answerTags
		questionTag += tagTags
		questionTag += questionClosingTag

		questionTags += questionTag

	xml = ""
	xml += headTag
	xml += quizOpeningTag
	xml += categoryTags
	xml += questionTags
	xml += quizClosingTag

	return xml
