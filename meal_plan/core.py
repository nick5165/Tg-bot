# meal_plan/core.py
from meal_plan.templates import create_weekly_meal_plan_prompt_template
from meal_plan.answer_schema import WeeklyMealPlan

from langchain.output_parsers import PydanticOutputParser

from typing import Any, Dict

from log import logger


def get_meal_plan(llm: Any, user_data: Dict[str, Any]) -> WeeklyMealPlan:
    parser = PydanticOutputParser(pydantic_object=WeeklyMealPlan)
    prompt_vars = {
        'instructions': parser.get_format_instructions(),
        "goal": user_data['goal'],
        "gender": user_data['gender'],
        "age": user_data['age'],
        "height": user_data['height'],
        "weight": user_data['weight'],
        "activity_level": user_data['activity_level'],
        "allergies": user_data.get('allergies', 'None'),
        'days': user_data.get('days', 7),
        'diet_type': user_data.get('diet_type', 'No specific diet')
    }

    chain = create_weekly_meal_plan_prompt_template | llm | parser
    meal_plan = chain.invoke(prompt_vars).model_dump()

    return meal_plan
