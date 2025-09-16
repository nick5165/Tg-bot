# meal_plan/templates.py
from langchain.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage


def create_weekly_meal_plan_prompt_template(input):
    weekly_meal_plan_prompt_template = ChatPromptTemplate.from_messages(
        [
            SystemMessage(
                content=(
                    "You are an experienced dietitian and nutritionist specializing in creating personalized meal plans. "
                    f"Your task is to create a detailed and balanced meal plan for **{input['days']} days** "
                    "for the user, taking into account their goals, physical parameters, activity level, allergies, "
                    "and dietary preferences. The plan should be in English and strictly adhere to the provided "
                    "response schema. Ensure that each dish has a realistic name, calorie content, and "
                    "protein, fat, and carbohydrate values. "
                    "**The number of meals per day should be tailored to the specified diet type: " 
                    "for standard diets, aim for 3-5 meals; for specific dietary needs (e.g., keto, intermittent fasting), "
                    "adjust the meal count accordingly based on best practices for that diet.**"
                )
            ),
            HumanMessage(
                content=(
                    "I need a meal plan. Here is my data:\n\n"
                    f"Goal: {input['goal']}\n"
                    f"Gender: {input['gender']}\n"
                    f"Age: {input['age']} years\n"
                    f"Height: {input['height']} cm\n"
                    f"Weight: {input['weight']} kg\n"
                    f"Activity Level: {input['activity_level']}\n"
                    f"Allergies: {input['allergies']}\n"
                    f"Number of Days: {input['days']}\n"
                    f"Diet Type: {input['diet_type']}\n\n"
                    f"Please format the response strictly according to the following instructions and JSON schema:\n{input['instructions']}"
                )
            )
        ]
    )
    return weekly_meal_plan_prompt_template
