from flask import Flask, render_template, jsonify, request
import logging
import conversion_helpers
app = Flask(__name__)

# Configure logging
logging.basicConfig(
	level=logging.DEBUG, # Capture DEBUG, INFO, WARNING, and ERROR
	format="%(asctime)s - %(levelname)s - %(message)s",
	handlers=[
		logging.StreamHandler(), # Logs to console
		logging.FileHandler("admin.log", mode="a") # Logs to file (append mode)
	]
)

@app.route("/")
def converter():
	#app.logger.debug("hello, logger")
	return render_template('converter.html')

@app.route("/upload", methods=['POST'])
def upload():
	# This route validates the user-provided CSV,
	# adds a "Tags" list with the required EO-tag to each question,
	# tacks on a default .xml filename based on the name of the requestfile,
	# and returns all data to the javascript for the user to add more tags to the questions
	# plus an overall category (intended to be the name of the class template in moodle).

	warning = "none"

	if 'file' not in request.files:
		warning = "No file key found."

	requestfile = request.files['file']
	if warning == "none":
		warning = "No file selected." if requestfile.filename == '' else "none"

	if warning == "none":
		warning = conversion_helpers.allowed_file(requestfile.filename)

	if warning == "none":
		warning = conversion_helpers.is_text_file(requestfile)

	if warning == "none":
		warning = conversion_helpers.checkValidity(requestfile)

	importedRowDicts = []
	if warning == "none":
		importedRowDicts = conversion_helpers.importRows(requestfile)
		warning = conversion_helpers.checkCompleteness(importedRowDicts)

	if warning == "none":
		warning = conversion_helpers.checkCorrectAnswers(importedRowDicts)

	# Add a tags key to each question, since they don't come with one from the CSV:
	for row in importedRowDicts:
		row['Tags'] = []
		row['Tags'].append(row['EO']) # EO is the one required tag; it is being added in a list to prepare for additional tags.

	data = {'questions': importedRowDicts, 'suggestedFilename': requestfile.filename.rsplit('.', 1)[0] + ".xml"}

	return jsonify(data) if warning == "none" else (jsonify({'error': warning}), 400)

@app.route("/makexml", methods=['POST'])
def makexml():
	# This route accepts all the data necessary to construct the xml (question data with added tag data, + category data)
	# and constructs the xml as one giant string, which gets passed back to the JavaScript for exporting as an xml file.
	warning = "none"

	data = request.json
	category = data.get('category', "")
	qs = data.get('qs', [])

	xml = conversion_helpers.generateXML(qs, category)
	data = {'xml': xml}

	return jsonify(data)

if __name__ == '__main__':
	app.run(debug=True)