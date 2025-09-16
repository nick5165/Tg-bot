import requests
from pyzbar.pyzbar import decode
from PIL import Image
from typing import Dict, Union

class Barcode_decoding:
    """
    Класс для распознавания штрихкодов на изображениях и получения информации о пищевой ценности продукта
    с использованием базы данных OpenFoodFacts.

    Пример использования:
        from PIL import Image

        image = Image.open("product.jpg") 
        decoder = Barcode_decoding(image)
        info = decoder.call()

        for key, value in info.items():
            print(f'{key}: {value}')
    """
    
    def __init__(self, image: Image.Image) -> None:
        decoded_objects = decode(image)
        self.barcode = ''
        for obj in decoded_objects:
            self.barcode = str(obj.data.decode('utf-8'))

    
    @staticmethod
    def get_value(nutriments, *keys):
        for key in keys:
            if key in nutriments:
                return nutriments[key]
        return "Нет данных"


    @staticmethod
    def replace_html(s):
        html_entities = {
            "&quot;": "\"",
            "&gt;"  : ">",
            "&lt;"  : "<",
            "&amp;" : "&"
         }
        for k, v in html_entities.items():
            s = s.replace(k, v)
        return s
            
    
    def get_product_from_barcode(self, barcode: str) -> Dict[str, Union[str, float, None]]:
        url = f"https://ru.openfoodfacts.org/api/v0/product/{barcode}.json"
        headers = {"Accept": "application/json"}
    
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return {"Ошибка": f"HTTP {response.status_code}"}
    
        data = response.json()
        if data.get("status") != 1:
            return {"Ошибка": "Товар не найден в базе Open Food Facts"}
    
        product = data["product"]
        nutriments = product.get("nutriments", {})

        answer = {
            "Название": product.get("product_name", "Не указано"),
            "Калории (на 100 г)": self.get_value(nutriments, "energy-kcal_100g", "energy_100g", "energy-kcal"),
            "Белки": self.get_value(nutriments, "proteins_100g", "proteins"),
            "Жиры": self.get_value(nutriments, "fat_100g", "fat"),
            "Углеводы": self.get_value(nutriments, "carbohydrates_100g", "carbohydrates"),
            # "Соль": self.get_value(nutriments, "salt_100g", "salt"),
            # "Сахар (g)": self.get_value(nutriments, "sugars_100g", "sugars"),
            # "Бренд": product.get("brands", "Не указан"),
        }        
        answer['Название'] = self.replace_html(answer['Название'])
        
        return answer 
        

    def call(self) -> Dict[str, Union[str, float, None]]:
        if not self.barcode:
            return {"Ошибка": "Штрихкод не расознан!"}
        else:
            decoded_data = self.get_product_from_barcode(self.barcode)
            return decoded_data#.items()
