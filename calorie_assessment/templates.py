from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage


def create_task_detect_chat_prompt_template(input):
    task_detect_chat_prompt_template = ChatPromptTemplate.from_messages(
        [
            SystemMessage(content='Are you an expert in estimating the calorie content of dishes. Your task is to estimate the calorie content of a dish based on its photo taken by the user.'),
            HumanMessage(
                content=[
                    {"type": "text", "text": f"Estimate the calorie content of this dishes in the photo. Determine the composition of the dishes, their size and other parameters from the picture. Form the response according to the instructions: {input['instructions']}"},
                    {"type": "image_url", "image_url": {"url": input['image_uri']}}
                ]
            )
        ]
    )
    return task_detect_chat_prompt_template.invoke({})
