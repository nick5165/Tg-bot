from calorie_assessment.image_as_base64 import get_image_as_base64_data_uri
from calorie_assessment.answer_schema import Dishes
from calorie_assessment.templates import create_task_detect_chat_prompt_template

from langchain.output_parsers import PydanticOutputParser

from typing import Any, Dict

def get_calories(llm: Any, image_path: str) -> Dict:
    parser = PydanticOutputParser(pydantic_object=Dishes)
    prompt_vars = {
        'instructions': parser.get_format_instructions(),
        'image_uri': get_image_as_base64_data_uri(image_path)
    }
    chain = create_task_detect_chat_prompt_template | llm | parser
    dishes = chain.invoke(prompt_vars).model_dump()

    for dish in dishes['dishes']:
        dish['min_calorie'] = sum([component['min_calorie'] for component in dish['components']])
        dish['max_calorie'] = sum([component['max_calorie'] for component in dish['components']])
        dish['likely_calorie'] = sum([component['likely_calorie'] for component in dish['components']])

    dishes['min_calorie'] = sum([dish['min_calorie'] for dish in dishes['dishes']])
    dishes['max_calorie'] = sum([dish['max_calorie'] for dish in dishes['dishes']])
    dishes['likely_calorie'] = sum([dish['likely_calorie'] for dish in dishes['dishes']])

    return dishes