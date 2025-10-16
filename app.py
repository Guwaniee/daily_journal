from flask import Flask, render_template, request, redirect
from tinydb import TinyDB

app = Flask(__name__)
db = TinyDB("notes.json")  # stores data locally as JSON

@app.route("/")
def home():
    notes = [r["text"] for r in db.all()]
    return render_template("index.html", notes=notes)

@app.route("/add", methods=["POST"])
def add():
    text = request.form.get("note", "").strip()
    if text:
        db.insert({"text": text})
    return redirect("/")

@app.route("/delete/<int:i>")
def delete(i):
    rows = db.all()
    if 0 <= i < len(rows):
        db.remove(doc_ids=[rows[i].doc_id])
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
