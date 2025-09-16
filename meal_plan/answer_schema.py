from pydantic import BaseModel, Field
from typing import List, Optional

class Ingredient(BaseModel):
    name: str = Field(
        ...,
        description="Name of the ingredient in Russian"
    )
    quantity_grams: Optional[float] = Field(
        None,
        description="Quantity of the ingredient in grams"
    )

class Meal(BaseModel):
    name: str = Field(
        ...,
        description="Name of the dish or meal in Russian"
    )
    meal_type: str = Field(
        ...,
        description="Type of meal (e.g., 'Breakfast', 'Lunch', 'Dinner') in Russian"
    )
    calories: int = Field(
        ...,
        description="Approximate calorie content of the meal in kcal"
    )
    protein: Optional[float] = Field(
        None,
        description="Approximate protein content in grams"
    )
    fat: Optional[float] = Field(
        None,
        description="Approximate fat content in grams"
    )
    carbs: Optional[float] = Field(
        None,
        description="Approximate carbohydrate content in grams"
    )
    ingredients: Optional[List[Ingredient]] = Field(
        None,
        description="List of ingredients with their quantities for the meal"
    )

class DayPlan(BaseModel):
    day_number: int = Field(
        ...,
        description="Day number in the meal plan (from 1 to 7)"
    )
    meals: List[Meal] = Field(
        ...,
        description="List of meals for the day, determined by the diet type and user needs"
    )

class WeeklyMealPlan(BaseModel):
    daily_plans: List[DayPlan] = Field(
        ...,
        description="List of meal plans for each of the specified days in Russian"
    )