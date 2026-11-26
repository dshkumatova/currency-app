import io
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from flask import Flask, Response, render_template, request

import rates

app = Flask(__name__)
app.json.ensure_ascii = False


def read_params():
    codes = request.args.getlist("code") or ["USD", "EUR"]
    days = request.args.get("days", 30, type=int)
    days = max(7, min(days, 365))
    return codes, days


@app.route("/")
def index():
    codes, days = read_params()
    currencies = rates.currency_list()
    df = rates.history(codes, days)
    table = rates.summary(df, codes) if not df.empty else None
    return render_template("index.html", currencies=currencies, codes=codes, days=days,
                           table=table, points=len(df))


@app.route("/chart.png")
def chart():
    codes, days = read_params()
    df = rates.history(codes, days)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for code in codes:
        if code in df:
            ax.plot(df["Дата"], df[code], marker="o", markersize=3, label=code)
    ax.set_title(f"Курсы валют ЦБ РФ за {days} дн.")
    ax.set_ylabel("Рублей за 1 единицу")
    ax.grid(True)
    ax.legend()
    fig.autofmt_xdate()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    plt.close(fig)
    return Response(buf.getvalue(), mimetype="image/png")


@app.route("/data.csv")
def data_csv():
    codes, days = read_params()
    df = rates.history(codes, days)
    csv = df.to_csv(index=False, sep=";", decimal=",")
    return Response(csv.encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rates.csv"})


@app.route("/api/rates")
def api_rates():
    codes, days = read_params()
    df = rates.history(codes, days)
    df = df.rename(columns={"Дата": "date"})
    df["date"] = df["date"].astype(str)
    return {"days": days, "codes": codes, "rates": df.to_dict(orient="records")}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
