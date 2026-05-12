from flask import Flask, render_template, request

import logo_gen

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            forma = request.form["forma"].strip()
            style = request.form["style"].strip()
            description = request.form["description"].strip()

            image_url = logo_gen.generate_logo(forma, style, description)
            return render_template("index.html", image=image_url)

        except Exception as e:
            return render_template("index.html", error=str(e))

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
