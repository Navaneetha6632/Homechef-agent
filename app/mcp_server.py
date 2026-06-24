import os
import sys
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("homechef-mcp")

@mcp.tool()
def get_ingredient_substitution(ingredient: str) -> str:
    """Returns common culinary substitutes for a given ingredient (useful for allergies or missing ingredients).
    
    Args:
        ingredient: The name of the ingredient (e.g., 'butter', 'egg', 'milk').
    """
    subs = {
        "butter": "applesauce, coconut oil, or margarine",
        "egg": "applesauce (1/4 cup), mashed banana, or flaxseed meal mixed with water",
        "milk": "almond milk, soy milk, oat milk, or coconut milk",
        "heavy cream": "coconut cream or milk mixed with melted butter",
        "all-purpose flour": "gluten-free blend flour, almond flour, or coconut flour",
        "soy sauce": "tamari or coconut aminos",
        "peanut": "sunflower seed butter or almonds"
    }
    key = ingredient.strip().lower()
    return subs.get(key, f"No standard substitute found for '{ingredient}'. Try using a similar food category item.")

@mcp.tool()
def convert_cooking_temp(temp: float, unit: str) -> str:
    """Converts a cooking temperature between Fahrenheit and Celsius.
    
    Args:
        temp: The numeric temperature value.
        unit: The unit of the temperature, either 'C' or 'F' (case-insensitive).
    """
    unit_upper = unit.strip().upper()
    if unit_upper == "C":
        converted = (temp * 9 / 5) + 32
        return f"{temp}°C is equivalent to {converted:.1f}°F"
    elif unit_upper == "F":
        converted = (temp - 32) * 5 / 9
        return f"{temp}°F is equivalent to {converted:.1f}°C"
    else:
        return "Invalid unit. Please specify 'C' or 'F'."

@mcp.tool()
def get_seasoning_ideas(cuisine: str) -> str:
    """Provides characteristic spices, herbs, and seasonings for a given cuisine type.
    
    Args:
        cuisine: The name of the cuisine type (e.g., 'italian', 'mexican', 'indian', 'thai').
    """
    seasonings = {
        "italian": "basil, oregano, garlic, rosemary, thyme, and parsley",
        "mexican": "cumin, chili powder, oregano, cilantro, garlic, and lime",
        "indian": "turmeric, cumin, coriander, garam masala, ginger, cardamom, and mustard seeds",
        "thai": "lemongrass, galangal, kaffir lime leaves, cilantro, thai basil, chili, and fish sauce",
        "french": "herbes de provence (thyme, rosemary, savory, marjoram, oregano), tarragon, chervil, and chives",
        "japanese": "soy sauce, mirin, dashi, miso, ginger, wasabi, and shiso"
    }
    key = cuisine.strip().lower()
    return seasonings.get(key, "A simple blend of garlic powder, salt, black pepper, and olive oil works universally.")

if __name__ == "__main__":
    mcp.run("stdio")
