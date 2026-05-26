import random
import os
import json
import tempfile
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request,make_response, jsonify
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, firestore
import os
from flask import Flask
from google import genai


firebase_key_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
local_key_file = "serviceAccountKey.json"
if firebase_key_json:
    temp_key_path = os.path.join(tempfile.gettempdir(), "serviceAccountKey.json")
    with open(temp_key_path, "w", encoding="utf-8") as f:
        f.write(firebase_key_json)
    cred = credentials.Certificate(temp_key_path)
elif os.path.exists(local_key_file):
    cred = credentials.Certificate(local_key_file)
else:
    raise RuntimeError(
        "請設定 FIREBASE_SERVICE_ACCOUNT_JSON 環境變數，或提供本地 serviceAccountKey.json。"
    )
firebase_admin.initialize_app(cred)

app = Flask(__name__)
client = genai.Client()


@app.route("/")
def index():
    link = "<h1>歡迎進入xxx的網站網頁</h1>"
    link += "<a href='/mis'>課程</a><hr>"
    link += "<a href='/today'>今天日期</a><hr>"
    link += "<a href='/about'>關於xx</a><hr>"
    link += "<a href='/welcome?nick=xx'>GET傳值</a><hr>"
    link += "<a href='/account'>POST傳值(帳號密碼)</a><hr>"
    link += "<a href='/operation'>數學運算</a><hr>"
    link += "<a href='/cup'>擲茭</a><hr>"
    link += "<a href='/spider4'>即將上架的電影</a><hr>"
    link += "<a href=/movie>讀取開眼電影即將上映影片，寫入Firestore</a><hr>"
    link += "<a href=/opendata>路口</a><hr>"
    link += "<a href=/weather>查詢氣象預報</a><hr>"
    link += "<a href=/rate>分級</a><hr>"
    link += "<a href='/demo'>網站</a><hr>"
    link += "<a href='/AI'>問AI</a><hr>"
    return link


@app.route("/weather", methods=["GET", "POST"])
def weather():
    forecast = None
    location_name = None
    error = None
    city = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()
        if not city:
            error = "請輸入欲查詢的縣市。"
        else:
            city = city.replace("台", "臺")
            token = os.getenv("CWA_API_KEY", "rdec-key-123-45678-011121314")
            if not token:
                error = "請先設定 CWA_API_KEY 環境變數。"
                data = None
            else:
                url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/F-C0032-001"
                params = {
                    "Authorization": token,
                    "format": "JSON",
                    "locationName": city,
                }
            try:
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
            except Exception as exc:
                error = f"無法取得氣象資料：{exc}"
                data = None

            if data and not error:
                locations = data.get("records", {}).get("location", [])
                if not locations:
                    error = "查無該縣市的氣象資料，請確認縣市名稱是否正確。"
                else:
                    location = locations[0]
                    location_name = location.get("locationName", city)
                    elements = {item.get("elementName"): item.get("time", []) for item in location.get("weatherElement", [])}
                    first_times = next(iter(elements.values()), [])
                    forecast = []
                    for idx, item in enumerate(first_times):
                        row = {
                            "startTime": item.get("startTime", ""),
                            "endTime": item.get("endTime", ""),
                        }
                        for key in ["Wx", "PoP", "MinT", "MaxT", "CI"]:
                            times = elements.get(key, [])
                            parameter = times[idx].get("parameter", {}) if idx < len(times) else {}
                            row[key] = parameter.get("parameterName", "")
                        forecast.append(row)

                    try:
                        db = firestore.client()
                        doc_ref = db.collection("氣象預報").document(f"{city}_{datetime.now().strftime('%Y%m%d%H%M%S')}")
                        doc_ref.set({
                            "city": city,
                            "locationName": location_name,
                            "queryAt": datetime.now().isoformat(),
                            "forecast": forecast,
                        })
                    except Exception as exc:
                        error = f"儲存至 Firestore 發生錯誤：{exc}"
    return render_template("weather.html", city=city, location_name=location_name, forecast=forecast, error=error)

@app.route("/spider4")
def sp1():
    url = "http://www.atmovies.com.tw/movie/next/"
    Data = requests.get(url)
    Data.encoding = "utf-8"
    sp = BeautifulSoup(Data.text, "html.parser")
    result = sp.select(".filmListAllX li")

    # 把結果整理成 HTML
    output = "<h2>即將上映電影</h2><hr>"
    for item in result:
        title = item.find("img").get("alt")  # 片名
        hyperlink = "http://www.atmovies.com.tw" + item.find("a").get("href")  # 超連結
        output += f"<a href='{hyperlink}' target='_blank'>{title}</a><br><br>"
    return output

@app.route("/mis")
def course():
    return "<h1>資訊管理導論</h1>"

@app.route("/today")
def today():
    now = datetime.now()
    date_str = now.strftime("%Y/%m/%d")
    return render_template("today.html", datetime=date_str)

@app.route("/about")
def about():
    return render_template("my.html")

@app.route("/welcome", methods=["GET"])
def welcome():
    user = request.args.get("nick", "訪客")
    return render_template("welcome.html", name=user)

@app.route("/account", methods=["GET", "POST"])
def account():
    if request.method == "POST":
        user = request.form.get("user")
        pwd = request.form.get("pwd")
        return f"您輸入的帳號是：{user}; 密碼為：{pwd}"
    return render_template("account.html")

@app.route("/rate")
def rate():
    #本週新片
    url = "https://www.atmovies.com.tw/movie/new/"
    Data = requests.get(url)
    Data.encoding = "utf-8"
    sp = BeautifulSoup(Data.text, "html.parser")
    lastUpdate = sp.find(class_="smaller09").text[5:]
    print(lastUpdate)
    print()

    result=sp.select(".filmList")

    for x in result:
        title = x.find("a").text
        introduce = x.find("p").text

        movie_id = x.find("a").get("href").replace("/", "").replace("movie", "")
        hyperlink = "http://www.atmovies.com.tw/movie/" + movie_id
        picture = "https://www.atmovies.com.tw/photo101/" + movie_id + "/pm_" + movie_id + ".jpg"

        r = x.find(class_="runtime").find("img")
        rate = ""
        if r != None:
            rr = r.get("src").replace("/images/cer_", "").replace(".gif", "")
            if rr == "G":
                rate = "普遍級"
            elif rr == "P":
                rate = "保護級"
            elif rr == "F2":
                rate = "輔12級"
            elif rr == "F5":
                rate = "輔15級"
            else:
                rate = "限制級"

        t = x.find(class_="runtime").text

        t1 = t.find("片長")
        t2 = t.find("分")
        showLength = t[t1+3:t2]

        t1 = t.find("上映日期")
        t2 = t.find("上映廳數")
        showDate = t[t1+5:t2-8]

        doc = {
            "title": title,
            "introduce": introduce,
            "picture": picture,
            "hyperlink": hyperlink,
            "showDate": showDate,
            "showLength": int(showLength),
            "rate": rate,
            "lastUpdate": lastUpdate
        }

        db = firestore.client()
        doc_ref = db.collection("本週電影含分級").document(movie_id)
        doc_ref.set(doc)
    return "本週新片已爬蟲及存檔完畢，網站最近更新日期為：" + lastUpdate

@app.route("/operation", methods=["GET", "POST"])
def operation():
    if request.method == "POST":
        try:
            x = float(request.form.get("x", 0))
            y = float(request.form.get("y", 0))
            opt = request.form.get("opt")
            if opt == "+": result = x + y
            elif opt == "-": result = x - y
            elif opt == "*": result = x * y
            elif opt == "/": result = x / y if y != 0 else "不能除以0"
            else: result = "運算子錯誤"
        except Exception:
            result = "輸入格式錯誤"
        return render_template("operation.html", result=result)
    return render_template("operation.html", result=None)

@app.route('/cup', methods=["GET"])
def cup():
    action = request.args.get('action')
    result = None
    if action == 'toss':
        x1, x2 = random.randint(0, 1), random.randint(0, 1)
        if x1 != x2: msg = "聖筊：表示神明允許、同意，或行事會順利。"
        elif x1 == 0: msg = "笑筊：表示神明一笑、不解，或者考慮中。"
        else: msg = "陰筊：表示神明否定、憤怒，或者不宜行事。"
        result = {
            "cup1": f"/static/{x1}.jpg",
            "cup2": f"/static/{x2}.jpg",
            "message": msg
        }
    return render_template('cup.html', result=result)

@app.route("/movie")
def movie():
    url = "http://www.atmovies.com.tw/movie/next/"
    Data = requests.get(url)
    Data.encoding = "utf-8"
    sp = BeautifulSoup(Data.text, "html.parser")
    result=sp.select(".filmListAllX li")
    lastUpdate = sp.find("div", class_="smaller09").text[5:]

    for item in result:
        picture = item.find("img").get("src").replace(" ", "")
        title = item.find("div", class_="filmtitle").text
        movie_id = item.find("div", class_="filmtitle").find("a").get("href").replace("/", "").replace("movie", "")
        hyperlink = "http://www.atmovies.com.tw" + item.find("div", class_="filmtitle").find("a").get("href")
        show = item.find("div", class_="runtime").text.replace("上映日期：", "")
        show = show.replace("片長：", "")
        show = show.replace("分", "")
        showDate = show[0:10]
        showLength = show[13:]

        doc = {
            "title": title,
            "picture": picture,
            "hyperlink": hyperlink,
            "showDate": showDate,
            "showLength": showLength,
            "lastUpdate": lastUpdate
        }

        db = firestore.client()
        doc_ref = db.collection("電影").document(movie_id)
        doc_ref.set(doc)
    return "近期上映電影已爬蟲及存檔完畢，網站最近更新日期為：" + lastUpdate

@app.route("/opendata", methods=["GET"])
def road():
    keyword = request.args.get("road", "").strip()
    road_name = keyword.replace("台", "臺") if keyword else ""
    local_file = os.path.join(os.path.dirname(__file__), "臺中市113年10月份十大高肇事路口.JSON")
    if os.path.exists(local_file):
        with open(local_file, "r", encoding="utf-8") as f:
            JsonData = json.load(f)
    else:
        url = "https://datacenter.taichung.gov.tw/swagger/OpenData/a1b899c0-511f-4e3d-b22b-814982a97e41"
        Data = requests.get(url, timeout=10)
        Data.raise_for_status()
        try:
            JsonData = Data.json()
        except ValueError:
            JsonData = json.loads(Data.text)

    if not isinstance(JsonData, list):
        return "資料格式錯誤，無法讀取路口資料。"

    results = []
    if road_name:
        for item in JsonData:
            location_name = item.get("路口名稱", "")
            if road_name in location_name:
                results.append(item)

    return render_template("opendata.html", keyword=road_name, results=results)

@app.route("/webhook", methods=["POST"])
def webhook3():
    # build a request object
    req = request.get_json(force=True)
    # fetch queryResult from json
    action =  req.get("queryResult").get("action")
    #msg =  req.get("queryResult").get("queryText")
    #info = "動作：" + action + "； 查詢內容：" + msg
    if (action == "rateChoice"):
        rate =  req.get("queryResult").get("parameters").get("rate")
        info = "我是楊博薰開發的電影聊天機器人,您選擇的電影分級是：" + rate + "，本週電影含分級：\n"
    db = firestore.client()
    collection_ref = db.collection("本週電影含分級")
    docs = collection_ref.get()
    result = ""
    for doc in docs:
        dict = doc.to_dict()
        if rate in dict["rate"]:
            result += "片名：" + dict["title"] + "\n"
            result += "介紹：" + dict["hyperlink"] + "\n\n"
    info += result
    return make_response(jsonify({"fulfillmentText": info}))


@app.route("/demo")
def demo():
    return render_template("demo.html")


@app.route("/AI")
def AI():
    # 每次使用者拜訪該路徑時，直接使用全域的 client 呼叫模型
    response = client.models.generate_content(
        model='gemini-3.5-flash',
        contents='我想查詢靜宜大學資管系的評價？',
    )
    
    # 回傳生成的文字
    return response.text


if __name__ == "__main__":
    app.run(debug=True)
