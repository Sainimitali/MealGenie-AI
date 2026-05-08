# app.py
import streamlit as st
import pandas as pd
import numpy as np
import pickle
from datetime import date
from db import get_connection  

st.set_page_config(page_title="MealGenie AI", layout="wide")

model = None
try:
    model = pickle.load(open("mealgenie_model.pkl", "rb"))
except Exception as e:
    st.warning("Model not loaded: " + str(e))
    model = None


def generate_recommendations(cal, carbs, fat, goal):
    recs = []
    goal = str(goal).lower()
    try:
        cal = float(cal); carbs = float(carbs); fat = float(fat)
    except:
        pass

    if goal == "loss":
        if cal > 1800:
            recs.append("Reduce calories: swap white rice → quinoa/oats; avoid deep-fried items.")
        if carbs > 250:
            recs.append("Lower carbs: prefer multigrain roti, reduce rice portions.")
        if fat > 70:
            recs.append("Lower fats: avoid fried foods; choose low-fat dairy.")
    elif goal == "gain":
        if cal < 2400:
            recs.append("Increase calories: add shakes, paneer, nuts, peanut butter.")
        if carbs < 200:
            recs.append("Add whole grains, potatoes, oats.")
        if fat < 60:
            recs.append("Include healthy fats: almonds, eggs, olive oil.")
    else:  # maintain / unknown
        recs.append("Balance meals: vegetables + protein + whole grains in each meal.")
    return recs

st.title("🍽 MealGenie AI")
menu = st.sidebar.selectbox("Menu", ["Home", "Log Meal", "Weekly Report", "AI Recommendations"])


if menu == "Home":
    st.header("Welcome to MealGenie AI")
    st.write("""
    MealGenie AI uses a local SQL database and a trained ML model to analyze weekly nutrition and give goal-based recommendations.
    Use the sidebar to log meals, view weekly summaries, and run AI analysis.
    """)


# LOG A MEAL

elif menu == "Log Meal":
    st.header("🍲 Log a Meal")

    user_id = st.number_input("User ID", min_value=1, value=1)
    food_id = st.number_input("Food ID", min_value=1, value=1)
    qty = st.number_input("Quantity (grams)", min_value=1, value=100)
    meal_type = st.selectbox("Meal Type", ["Breakfast", "Lunch", "Dinner", "Snack"])
    meal_date = st.date_input("Date", value=date.today())

    if st.button("Save Meal"):
        conn = None
        cur = None
        try:
            conn = get_connection()
            cur = conn.cursor()
            query = """
                INSERT INTO MealLog(UserID, FoodID, Date, MealType, Quantity_g)
                VALUES (%s, %s, %s, %s, %s)
            """
            cur.execute(query, (int(user_id), int(food_id), meal_date.strftime("%Y-%m-%d"), meal_type, int(qty)))
            conn.commit()
            st.success("Meal saved successfully.")
        except Exception as e:
            st.error("DB Insert error: " + str(e))
        finally:
            if cur is not None:
                try:
                    cur.close()
                except:
                    pass
            if conn is not None:
                try:
                    conn.close()   # returns connection to pool
                except:
                    pass

# WEEKLY REPORT

elif menu == "Weekly Report":
    st.header("📊 Weekly Nutrition Report")
    user_id = st.number_input("Enter User ID", min_value=1, value=1)

    if st.button("Generate Report"):
        conn = None
        try:
            conn = get_connection()
            sql = "SELECT * FROM vw_weekly_totals WHERE UserID = %s ORDER BY Yr, Wk;"
            df = pd.read_sql(sql, conn, params=(int(user_id),))
            if df.empty:
                st.info("No report found for this user.")
            else:
                st.dataframe(df)
                # quick chart of major nutrients
                chart_df = df[['TotalCalories','TotalProtein','TotalCarbs','TotalFat']]
                # set an index to avoid matplotlib warnings
                st.line_chart(chart_df)
        except Exception as e:
            st.error("DB read error: " + str(e))
        finally:
            if conn is not None:
                try:
                    conn.close()
                except:
                    pass

# AI RECOMMENDATIONS

elif menu == "AI Recommendations":
    st.header("🤖 AI-Based Diet Analysis")
    user_id = st.number_input("User ID for AI Check", min_value=1, value=1)

    if st.button("Analyze Latest Week"):
        conn = None
        try:
            conn = get_connection()
            sql = "SELECT * FROM vw_weekly_totals WHERE UserID = %s ORDER BY Yr DESC, Wk DESC LIMIT 1"
            df = pd.read_sql(sql, conn, params=(int(user_id),))
            if df.empty:
                st.info("No weekly data found for this user.")
            else:
                st.write("Latest weekly summary:")
                st.dataframe(df)

                cal = float(df['TotalCalories'].iloc[0])
                prot = float(df['TotalProtein'].iloc[0])
                carbs = float(df['TotalCarbs'].iloc[0])
                fat = float(df['TotalFat'].iloc[0])
                goal = df['Goal'].iloc[0]

                # Model prediction
                if model is not None:
                    x = np.array([[cal, prot, carbs, fat]])
                    try:
                        pred = model.predict(x)[0]
                        if pred == 1:
                            st.success(" ON TRACK")
                        else:
                            st.error("OFF TRACK")
                    except Exception as me:
                        st.warning("Model prediction error: " + str(me))
                else:
                    st.warning("ML model not loaded; using rule-based recommendations only.")

                st.subheader("Recommendations")
                recs = generate_recommendations(cal, carbs, fat, goal)
                for r in recs:
                    st.write("• " + r)

        except Exception as e:
            st.error("AI analyze error: " + str(e))
        finally:
            if conn is not None:
                try:
                    conn.close()
                except:
                    pass