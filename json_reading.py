import json 
import os 
import psycopg2

from flask import Flask,jsonify

app = Flask(__name__)

hostname = 'localhost' 
database = 'postgres' 
username = 'postgres' 
pwd = 'root' 
port_id = 5432


def connect_db():
    conn = psycopg2.connect(
        host=hostname,
        dbname=database,
        user=username,
        password=pwd,
        port=port_id
    )
    cur = conn.cursor()

    return conn,cur

def validate_data(record):

    if not isinstance(record.get('order_id'), str):
        return False

    if not isinstance(record.get('user_id'), str):
        return False

    if not isinstance(record.get('product_id'), str):
        return False

    if not isinstance(record.get('quantity'), int):
        return False

    if not isinstance(record.get('price'), (int, float)):
        return False

    if not isinstance(record.get('payment_mode'), str):
        return False

    if not isinstance(record.get('order_ts'), str):
        return False

    if not isinstance(record.get('delivery_city'), str):
        return False

    return True


def reject_invalid(record):
    return (
        record['payment_mode'] in ('CARD', 'UPI', 'COD') and
        record['quantity'] >= 1 and
        record['price'] > 1
    )


def create_table(conn, cur):
    drop_query = 'DROP TABLE IF EXISTS Orders'
    cur.execute(drop_query)

    create_query = '''
    CREATE TABLE orders (
    order_id VARCHAR(20) NOT NULL PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL,
    product_id VARCHAR(20) NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    payment_mode VARCHAR(10) NOT NULL,
    order_ts TIMESTAMP NOT NULL,
    delivery_city VARCHAR(50) NOT NULL
);

    '''
    cur.execute(create_query)

    conn.commit()

    print("Table created Successfully")


    
def fraud_detection_5order(conn,cur,user_id):


    fraud_5orders_query = ''' select user_id from orders where order_ts >= NOW() - INTERVAL '10 minutes' 
        group by user_id having COUNT(*)>=5 '''
    
    cur.execute(fraud_5orders_query)
    
    result_fraud_5order = cur.fetchall()

    for i in result_fraud_5order:
        if i[0]==user_id:
            return True
    
    return False
    


def fraud_detection_3xprice(conn,cur,user_id,price):

    fraud_3xprice_query = f''' select avg(price) from order where user_id = {user_id}'''

    cur.execute(fraud_3xprice_query)

    result_3xprice = cur.fetchone()


    if result_3xprice[0] is not None and price > 3 * float(result_3xprice[0]):
        return True 
    
    return False

    

def insert_data(record, conn, cur):

    if not fraud_detection_5order(conn,cur, record['user_id']):
        insert_query = '''
            INSERT INTO orders (
                order_id, user_id, product_id, quantity, price, payment_mode, order_ts, delivery_city
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (order_id) DO UPDATE
            SET user_id = EXCLUDED.user_id,
                product_id = EXCLUDED.product_id,
                quantity = EXCLUDED.quantity,
                price = EXCLUDED.price,
                payment_mode = EXCLUDED.payment_mode,
                order_ts = EXCLUDED.order_ts,
                delivery_city = EXCLUDED.delivery_city;
        '''
        cur.execute(insert_query, (
            record['order_id'], record['user_id'], record['product_id'],
            record['quantity'], record['price'], record['payment_mode'],
            record['order_ts'], record['delivery_city']
        ))
        conn.commit()
    else:
        print("Invalid Data ")

def creating_table(path,cur,conn):

    with open(path,'r') as file:
        data = json.load(file)
        create_table(conn,cur)
        
        for record in data:
            if(validate_data(record) and reject_invalid(record)):
                insert_data(record,conn,cur)
            else:
                print("Invalid Data Not able to insert into table")

def product_analysis(conn,cur):

    top_selling_city_query = ''' 
        SELECT
            product_id,
            delivery_city,
            count_products,
            RANK() OVER (
                PARTITION BY delivery_city
                ORDER BY count_products DESC
            ) AS product_rank
        FROM (
            SELECT
                product_id,
                delivery_city,
                COUNT(*) AS count_products
            FROM orders
            GROUP BY delivery_city, product_id
        ) t
        ORDER BY delivery_city, product_rank;'''
    


@app.route("/metrics/daily-revenue", methods=["GET"])
def daily_revenue_query_fun():

    conn,cur = connect_db()

    daily_revenue_query = '''select CAST(order_ts AS DATE) as date_time,sum(price) 
        from orders group by date_time '''
    
    cur.execute(daily_revenue_query)

    result_daily_revenue = cur.fetchall()

    revenue_list = [{"date": str(row[0]), "revenue": float(row[1])} for row in result_daily_revenue]

    return revenue_list

    
@app.route("/metrics/hourly-revenue", methods=["GET"])
def hourly_revenue_query_fun():
    
    conn,cur = connect_db()
    hourly_revenue_query = '''select CAST(order_ts AS DATE) as date_time ,
        EXTRACT(HOUR from order_ts) as hours ,sum(price)
        from orders group by hours,date_time order by date_time'''
    
    cur.execute(hourly_revenue_query)

    result_hourly_revenue = cur.fetchall()

    revenue_list = [{"date": str(row[0]), "hours": int(row[1]) , "revenue":float(row[2])} for row in result_hourly_revenue]

    return revenue_list
  

@app.route("/metrics/city-wise-revenue", methods=["GET"])
def city_wise_revenue_query_fun():

    conn,cur = connect_db()

    city_wise_revenue_query = ''' select delivery_city, sum(price) from orders group by delivery_city'''

    cur.execute(city_wise_revenue_query)

    result_city_wise_revenue = cur.fetchall()
    
    revenue_list = [{"date": str(row[0]), "revenue": float(row[1])} for row in result_city_wise_revenue]

    return revenue_list

@app.route('/metrics/top-users',method=['GET'])
def top10_users_queries():
    
    conn,cur = connect_db()

    last_week_spend_query = ''' select user_id,sum(price) as spend_amount
        from orders where order_id in (select order_id from orders where order_ts >= CURRENT_DATE - INTERVAL '7 DAY'
        ) group by user_id order by spend_amount desc limit 10'''
    
    cur.execute(last_week_spend_query)

    result_last_week_spend = cur.fetchall()


    result_data = [{"user_id":int(row[0]) , "revenue" : float(row[1])} for row in result_last_week_spend]

    return result_data



  # avg_order_value_query = '''select user_id,ROUND(avg(price),2) as avg_order_value
    #     from orders group by user_id'''
    

    # cur.execute(avg_order_value_query)

    # result_avg_order_value = cur.fetchall()

    # for i in result_avg_order_value:
    #     print(i[0],i[1])




       #-----------------city wise top selling products
#     SELECT
#     product_id,
#     delivery_city,
#     count_products,
#     RANK() OVER (
#         PARTITION BY delivery_city
#         ORDER BY count_products DESC
#     ) AS product_rank
# FROM (
#     SELECT
#         product_id,
#         delivery_city,
#         COUNT(*) AS count_products
#     FROM orders
#     GROUP BY delivery_city, product_id
# ) t
# ORDER BY delivery_city, product_rank;



path = os.getcwd()

new_path = os.path.join('orders.json')

conn = None
cur = None

try:
    conn, cur = connect_db()
    
    creating_table(new_path,cur,conn)


except Exception as e:
    print("Error:", e)
    if conn is not None:
        conn.rollback()

finally:
    if cur is not None:
        cur.close()
    if conn is not None:
        conn.close()





