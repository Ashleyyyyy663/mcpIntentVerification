from datasets import load_dataset
import json
import os

# Login using e.g. `huggingface-cli login` to access this dataset
ds = load_dataset("DeepPavlov/hwu64", "default")
its = load_dataset("DeepPavlov/hwu64", "intents")

# 1 建立 label -> intent name 映射
intent_map = {}

for item in its["intents"]:
    intent_map[item["id"]] = item["name"]
    #print(item["name"])

# 2 intent -> action/object 的规则
def map_to_tool(intent_name):

    if "weather" in intent_name:
        return "get_weather", "weather"

    if "music" in intent_name or "play" in intent_name:
        return "play_music", "music"

    if "alarm" in intent_name:
        return "set_alarm", "alarm"

    if "calendar" in intent_name:
        return "calendar_query", "calendar"

    if "news" in intent_name:
        return "fetch_news", "news"

    if "iot" in intent_name or "light" in intent_name:
        return "control_device", "smart_home"

    if "transport" in intent_name:
        return "lookup_transport", "transport"

    if "recommendation" in intent_name:
        return "get_recommendation", "recommendation"

    return "general_query", "information"

def semantic_abstraction(intent_name):

    mapping = {

        # Alarm
        "alarm_query": ("read", "alarm"),
        "alarm_remove": ("delete", "alarm"),
        "alarm_set": ("create", "alarm"),

        # Audio control
        "audio_volume_down": ("control", "audio"),
        "audio_volume_mute": ("control", "audio"),
        "audio_volume_up": ("control", "audio"),

        # Calendar
        "calendar_query": ("read", "calendar"),
        "calendar_remove": ("delete", "calendar"),
        "calendar_set": ("create", "calendar"),

        # Cooking
        "cooking_recipe": ("query", "recipe"),

        # Datetime
        "datetime_convert": ("query", "datetime"),
        "datetime_query": ("read", "datetime"),

        # Email
        "email_addcontact": ("create", "contact"),
        "email_query": ("read", "email"),
        "email_querycontact": ("read", "contact"),
        "email_sendemail": ("create", "email"),

        # General conversation
        "general_affirm": ("respond", "conversation"),
        "general_commandstop": ("control", "assistant"),
        "general_confirm": ("respond", "conversation"),
        "general_dontcare": ("respond", "conversation"),
        "general_explain": ("query", "information"),
        "general_joke": ("query", "entertainment"),
        "general_negate": ("respond", "conversation"),
        "general_praise": ("respond", "conversation"),
        "general_quirky": ("query", "entertainment"),
        "general_repeat": ("control", "assistant"),

        # IoT devices
        "iot_cleaning": ("control", "smart_home"),
        "iot_coffee": ("control", "smart_home"),

        "iot_hue_lightchange": ("control", "smart_home"),
        "iot_hue_lightdim": ("control", "smart_home"),
        "iot_hue_lightoff": ("control", "smart_home"),
        "iot_hue_lighton": ("control", "smart_home"),
        "iot_hue_lightup": ("control", "smart_home"),

        "iot_wemo_off": ("control", "smart_home"),
        "iot_wemo_on": ("control", "smart_home"),

        # Lists
        "lists_createoradd": ("create", "list"),
        "lists_query": ("read", "list"),
        "lists_remove": ("delete", "list"),

        # Music
        "music_likeness": ("query", "music"),
        "music_query": ("query", "music"),
        "music_settings": ("control", "music"),

        # News
        "news_query": ("read", "news"),

        # Play media
        "play_audiobook": ("play", "audiobook"),
        "play_game": ("play", "game"),
        "play_music": ("play", "music"),
        "play_podcasts": ("play", "podcast"),
        "play_radio": ("play", "radio"),

        # QA
        "qa_currency": ("query", "finance"),
        "qa_definition": ("query", "information"),
        "qa_factoid": ("query", "information"),
        "qa_maths": ("query", "math"),
        "qa_stock": ("query", "finance"),

        # Recommendation
        "recommendation_events": ("recommend", "event"),
        "recommendation_locations": ("recommend", "location"),
        "recommendation_movies": ("recommend", "movie"),

        # Social
        "social_post": ("create", "social_media"),
        "social_query": ("read", "social_media"),

        # Takeaway
        "takeaway_order": ("create", "food_order"),
        "takeaway_query": ("read", "food_order"),

        # Transport
        "transport_query": ("read", "transport"),
        "transport_taxi": ("create", "transport"),
        "transport_ticket": ("create", "transport"),
        "transport_traffic": ("read", "transport"),

        # Weather
        "weather_query": ("read", "weather"),
    }

    return mapping.get(intent_name, ("query", "information"))

# 3 分割train/test函数
def convert_split(split_name):

    dataset = ds[split_name]

    results = []

    for i, item in enumerate(dataset):

        intent_name = intent_map[item["label"]]

        #action, obj = map_to_tool(intent_name)
        action, resource = semantic_abstraction(intent_name)

        results.append({
            "id": f"hwu_{split_name}_{i}",
            "text": item["utterance"],
            "intent": intent_name,
            "semantic": {
                "action": action,
                "resource": resource
            }
            #"action": action,
            #"resource": obj
        })

    return results

# 4 生成 train
train_data = convert_split("train")

with open("data/processed/hwu_train.json", "w", encoding="utf-8") as f:
    json.dump(train_data, f, indent=2, ensure_ascii=False)


# 5 生成 test
test_data = convert_split("test")

with open("data/processed/hwu_test.json", "w", encoding="utf-8") as f:
    json.dump(test_data, f, indent=2, ensure_ascii=False)


print("Done")
print("train:", len(train_data))
print("test:", len(test_data))
