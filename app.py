from flask import Flask, render_template, request, jsonify, send_file
import os
from summatizer import process_meeting, process_youtube
from pdf_generator import create_summary_pdf
from email_sender import send_summary_email

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {"mp3", "wav", "m4a", "ogg", "mpeg", "mp4"}


def allowed_file(filename):
    return "." in filename and \
           filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/summarize", methods=["POST"])
def summarize():
    if "audio" not in request.files:
        return jsonify({"error": "No file received!"}), 400
    file = request.files["audio"]
    if file.filename == "":
        return jsonify({"error": "No file selected!"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Only MP3, WAV, M4A files are allowed"}), 400
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)
    try:
        result = process_meeting(filepath)
        pdf_path = create_summary_pdf(result, file.filename)
        result["pdf_filename"] = os.path.basename(pdf_path)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Something went wrong: {str(e)}"}), 500


@app.route("/summarize-youtube", methods=["POST"])
def summarize_youtube():
    data = request.json
    youtube_url = data.get("url", "").strip()
    if not youtube_url:
        return jsonify({"error": "Please provide a YouTube URL!"}), 400
    if "youtube.com" not in youtube_url and "youtu.be" not in youtube_url:
        return jsonify({"error": "Please provide a valid YouTube URL!"}), 400
    try:
        result = process_youtube(youtube_url)
        pdf_path = create_summary_pdf(result, "youtube_video")
        result["pdf_filename"] = os.path.basename(pdf_path)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Something went wrong: {str(e)}"}), 500


@app.route("/download/<filename>")
def download_pdf(filename):
    pdf_path = os.path.join("pdfs", filename)
    return send_file(pdf_path, as_attachment=True)


@app.route("/send-email", methods=["POST"])
def send_email():
    data = request.json
    email = data.get("email")
    summary_data = data.get("summary_data")
    if not email:
        return jsonify({"error": "Please provide an email address!"}), 400
    success = send_summary_email(email, summary_data)
    if success:
        return jsonify({"message": f"Summary sent to {email} successfully!"})
    else:
        return jsonify({"error": "Failed to send email"}), 500


if __name__ == "__main__":
    print("Starting AI Summarizer...")
    app.run(debug=True, port=5000)