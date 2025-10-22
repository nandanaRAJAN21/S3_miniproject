from flask import Flask, render_template, request
import google.generativeai as genai
import os, markdown

# === Replace with your real API key or set GOOGLE_API_KEY in your environment ===
os.environ.setdefault("GOOGLE_API_KEY", "AIzaSyB1QZmqToYH1034FZUQQN_sFnPjE9SDgCc")
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])

app = Flask(__name__)

# Initialize the AI model
model = genai.GenerativeModel("gemini-2.5-flash")


# === AI Function ===
def generate_grocery_plan(
    current_weight, height, age, gender,
    target_change, time_period,
    dietary_preferences, fitness_goals, lifestyle_factors,
    dietary_restrictions, health_conditions, user_query, budget, plan_duration
):
    prompt = f"""
You are an AI grocery optimizer. Create a customized grocery list and meal plan
based on the information below. Use current average Indian market prices (BigBasket, JioMart).

User info:
- Current weight: {current_weight} kg
- Height: {height} cm
- Age: {age} years
- Gender: {gender}
- Target change: {target_change} kg
- Time period: {time_period}
- Dietary preferences: {dietary_preferences}
- Fitness goals: {fitness_goals}
- Activity level: {lifestyle_factors}
- Dietary restrictions: {dietary_restrictions}
- Health conditions: {health_conditions}
- Extra query: {user_query}
- Budget ₹: {budget}
- Plan Duration: {plan_duration} days/weeks

Instructions:
1. Estimate daily calorie needs (TDEE) using Mifflin-St Jeor formula and activity factor.
2. Apply calorie deficit/surplus depending on goal and time period.
3. Provide grocery list with item, quantity, cost (₹), and kcal.
4. Include meal plan (at least 2 days) with calories per meal.
5. Give nutritional highlights and optimization tips.
"""
    response = model.generate_content(prompt)
    return response.text if response else "No response from AI model."


# === Route: Home ===
@app.route('/')
def home():
    return render_template('index.html')


# === Route: Generate Plan ===
@app.route('/generate', methods=['POST'])
def generate():
    # Text inputs
    dietary_preferences = request.form.get('dietary_preferences', '')
    fitness_goals = request.form.get('fitness_goals', '')
    lifestyle_factors = request.form.get('lifestyle_factors', '')
    dietary_restrictions = request.form.get('dietary_restrictions', '')
    health_conditions = request.form.get('health_conditions', '')
    user_query = request.form.get('user_query', '')
    time_period = request.form.get('time_period', '')
    gender = request.form.get('gender', 'Other')

    # Numeric inputs (with default fallback)
    try:
        current_weight = float(request.form.get('current_weight', 60))
    except:
        current_weight = 60

    try:
        height = float(request.form.get('height', 170))
    except:
        height = 170

    try:
        age = int(request.form.get('age', 28))
    except:
        age = 28

    try:
        target_change = float(request.form.get('target_change', 0))
    except:
        target_change = 0

    try:
        budget = float(request.form.get('budget', 1000))
    except:
        budget = 1000

    try:
        plan_duration = int(request.form.get('plan_duration', 3))
    except:
        plan_duration = 3

    # === Validation check: warn if unrealistic combo ===
    if budget / plan_duration < 50:
        warning = f"⚠️ Warning: The budget ₹{budget} seems too low for {plan_duration} days. Please increase your budget or reduce plan days for realistic results."
    else:
        warning = None

    # === Generate AI output ===
    result = generate_grocery_plan(
        current_weight, height, age, gender,
        target_change, time_period,
        dietary_preferences, fitness_goals, lifestyle_factors,
        dietary_restrictions, health_conditions, user_query, budget, plan_duration
    )

    html_result = markdown.markdown(result)

    return render_template(
        'output.html',
        result=html_result,
        diet_type=dietary_preferences,
        goal=fitness_goals,
        budget=budget,
        plan_duration=plan_duration,
        warning=warning
    )


if __name__ == '__main__':
    app.run(debug=True)
