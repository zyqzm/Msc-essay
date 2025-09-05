#!/usr/bin/python
# coding=utf-8
import sqlite3
import pandas as pd
from flask import Flask, render_template, jsonify, request
import warnings
import joblib
warnings.filterwarnings('ignore')

app = Flask(__name__)
login_name = None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/introduce')
def introduce():
    return render_template('introduce.html')


@app.route('/defect_predict')
def defect_predict():
    return render_template('defect_predict.html')


# ------------ API 接口 -------------
@app.route('/check_login')
def check_login():
    """判断用户是否登录"""
    return jsonify({'username': login_name, 'login': login_name is not None})


@app.route('/register/<name>/<password>')
def register(name, password):
    conn = sqlite3.connect('user_info.db')
    cursor = conn.cursor()

    check_sql = "SELECT * FROM sqlite_master where type='table' and name='user'"
    cursor.execute(check_sql)
    results = cursor.fetchall()
    if len(results) == 0:
        sql = """
                CREATE TABLE user(
                    name CHAR(256),
                    password CHAR(256)
                );
                """
        cursor.execute(sql)
        conn.commit()
        print('Creating database tables was successful!')

    sql = "INSERT INTO user (name, password) VALUES (?,?);"
    cursor.executemany(sql, [(name, password)])
    conn.commit()
    return jsonify({'info': 'User registration was successful!', 'status': 'ok'})


@app.route('/login/<name>/<password>')
def login(name, password):
    global login_name
    conn = sqlite3.connect('user_info.db')
    cursor = conn.cursor()

    check_sql = "SELECT * FROM sqlite_master where type='table' and name='user'"
    cursor.execute(check_sql)
    results = cursor.fetchall()
    # 数据库表不存在
    if len(results) == 0:
        # 创建数据库表
        sql = """
                CREATE TABLE user(
                    name CHAR(256),
                    password CHAR(256)
                );
                """
        cursor.execute(sql)
        conn.commit()
        print('Creating database tables was successful!')

    sql = "select * from user where name='{}' and password='{}'".format(name, password)
    cursor.execute(sql)
    results = cursor.fetchall()

    login_name = name
    if len(results) > 0:
        return jsonify({'info': name + 'The user login was successful!', 'status': 'ok'})
    else:
        return jsonify({'info': 'The current user does not exist!', 'status': 'error'})


# 加载训练好的模型权重
print("load logistic regression model...")
model = joblib.load('logistic_regression_model.pkl')

@app.route('/submit_and_predict', methods=['POST'])
def submit_and_predict():

    test_file = request.files['file']
    filename = test_file.filename

    test_file_path = './static/predict_test/{}'.format(filename)
    test_file.save(test_file_path)

    test_data = pd.read_csv(test_file_path)
    test_data.columns = test_data.columns.str.strip().str.replace('"', '')
    df_columns = ['radius_mean', 'perimeter_mean', 'area_mean', 'compactness_mean', 'concavity_mean', 'concave points_mean', 'radius_se',
       'perimeter_se', 'area_se', 'radius_worst', 'perimeter_worst', 'area_worst', 'compactness_worst', 'concavity_worst',
       'concave points_worst']
    test_data = test_data[df_columns]

    preds_proba = model.predict_proba(test_data)[:, 1]
    pred_labels = (preds_proba > 0.5).astype(int)

    header = ''
    cols = ['predict']
    cols.extend(df_columns)

    for col in cols:
        if col == 'predict':
            header += '<th style="color: red;">' + col + '</th>'
        else:
            header += '<th>' + col + '</th>'

    rows = ''
    for pred_y, sample in zip(pred_labels, test_data.values.tolist()):
        row = '<tr><td>{}</td>'.format(
            '<b style="color:red">malignant</b>' if pred_y == 1 else '<span style="color:green">benign</span>')
        for d in sample:
            row += '<td>' + str(round(d, 3)) + '</td>'
        row += '</tr>'
        rows += row

    return jsonify({
        'success': True,
        'header': header,
        'rows': rows
    })


if __name__ == "__main__":
    app.run(host='127.0.0.1', debug=True)
