from pydantic import BaseModel, Field
from typing import List


class DishComponents(BaseModel):
    component_name: str = Field(
        ...,
        description='Dish component name in Russian'
    )
    description: str = Field(
        ...,
        description='Description of dish component in Russian'
    )
    min_calorie: int = Field(
        ...,
        description='Lower calorie rating'
    )
    max_calorie: int = Field(
        ...,
        description='Upper calorie rating'
    )
    likely_calorie: int = Field(
        ...,
        description='The most likely amount of calories'
    )


class Dish(BaseModel):
    dish_name: str = Field(
        ...,
        description='Dish name in Russian'
    )
    description: str = Field(
        ...,
        description='Description of dish in Russian'
    )
    components: List[DishComponents] = Field(
        ...,
        description='Components of the dish'
    )


class Dishes(BaseModel):
    dishes: List[Dish] = Field(
        ...,
        description='List of dishes extracted from the photo'
    )