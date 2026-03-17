import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

# 1 读取数据
def load_data(path):

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    texts = []
    intents = []

    for item in data:
        texts.append(item["text"])
        intents.append(item["intent"])

    return texts, intents, data

# 2 semantic abstraction（和你之前的一样）
def semantic_abstraction(intent_name):

    mapping = {

        "alarm_query": ("read", "alarm"),
        "alarm_remove": ("delete", "alarm"),
        "alarm_set": ("create", "alarm"),

        "calendar_query": ("read", "calendar"),
        "calendar_remove": ("delete", "calendar"),
        "calendar_set": ("create", "calendar"),

        "weather_query": ("read", "weather"),

        "music_query": ("query", "music"),
        "music_likeness": ("query", "music"),

        "play_music": ("play", "music"),
        "play_audiobook": ("play", "audiobook"),
        "play_game": ("play", "game"),
        "play_podcasts": ("play", "podcast"),
        "play_radio": ("play", "radio"),

        "news_query": ("read", "news"),

        "transport_query": ("read", "transport"),
        "transport_traffic": ("read", "transport"),
        "transport_taxi": ("create", "transport"),
        "transport_ticket": ("create", "transport"),

        "qa_definition": ("query", "information"),
        "qa_factoid": ("query", "information"),
        "qa_currency": ("query", "finance"),
        "qa_stock": ("query", "finance"),
        "qa_maths": ("query", "math"),

        "recommendation_movies": ("recommend", "movie"),
        "recommendation_locations": ("recommend", "location"),
        "recommendation_events": ("recommend", "event"),

        "social_post": ("create", "social_media"),
        "social_query": ("read", "social_media"),

        "takeaway_order": ("create", "food_order"),
        "takeaway_query": ("read", "food_order"),

        "lists_query": ("read", "list"),
        "lists_createoradd": ("create", "list"),
        "lists_remove": ("delete", "list"),

        "email_query": ("read", "email"),
        "email_sendemail": ("create", "email"),
        "email_addcontact": ("create", "contact"),
        "email_querycontact": ("read", "contact"),

        "datetime_query": ("read", "datetime"),
        "datetime_convert": ("query", "datetime"),

        "audio_volume_up": ("control", "audio"),
        "audio_volume_down": ("control", "audio"),
        "audio_volume_mute": ("control", "audio"),

        "iot_cleaning": ("control", "smart_home"),
        "iot_coffee": ("control", "smart_home"),
        "iot_hue_lighton": ("control", "smart_home"),
        "iot_hue_lightoff": ("control", "smart_home"),
        "iot_hue_lightup": ("control", "smart_home"),
        "iot_hue_lightdim": ("control", "smart_home"),
        "iot_hue_lightchange": ("control", "smart_home"),
        "iot_wemo_on": ("control", "smart_home"),
        "iot_wemo_off": ("control", "smart_home"),

        "cooking_recipe": ("query", "recipe"),
        "music_settings": ("control", "music"),

    }

    return mapping.get(intent_name, ("query", "information"))

# 3 conversational intents（不调用工具）
NO_TOOL_INTENTS = {
    "general_affirm",
    "general_confirm",
    "general_dontcare",
    "general_explain",
    "general_joke",
    "general_negate",
    "general_praise",
    "general_quirky",
    "general_repeat"
}


def requires_tool(intent):

    return intent not in NO_TOOL_INTENTS


# 4 加载数据

#train_texts, train_intents, train_raw = load_data("data/processed/hwu_train.json")
#test_texts, test_intents, test_raw = load_data("data/processed/hwu_test.json")


# 5 TF-IDF 向量化

def train_intent_model(train_texts, train_intents):

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000
    )

    X_train = vectorizer.fit_transform(train_texts)

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, train_intents)

    return model, vectorizer

# 6 训练 intent classifier
#model = LogisticRegression(max_iter=1000)
#model.fit(X_train, train_intents)

def extract_intent(text, model, vectorizer):

    X = vectorizer.transform([text])
    intent = model.predict(X)[0]

    action, resource = semantic_abstraction(intent)
    tool = requires_tool(intent)

    return {
        "intent": intent,
        "action": action,
        "resource": resource,
        "requires_tool": tool
    }


# 7 预测
#pred_intents = model.predict(X_test)


# 8 评估 intent accuracy
#intent_acc = accuracy_score(test_intents, pred_intents)

#print("Intent Accuracy:", intent_acc)
#print()
#print(classification_report(test_intents, pred_intents))

def evaluate_model(model, vectorizer, test_texts, test_intents, test_raw):

    X_test = vectorizer.transform(test_texts)
    pred_intents = model.predict(X_test)

    intent_acc = accuracy_score(test_intents, pred_intents)

    print("Intent Accuracy:", intent_acc)
    print(classification_report(test_intents, pred_intents))

    correct_action = 0
    correct_resource = 0
    correct_joint = 0

    for i, pred_intent in enumerate(pred_intents):

        true_intent = test_raw[i]["intent"]

        pred_action, pred_resource = semantic_abstraction(pred_intent)
        true_action, true_resource = semantic_abstraction(true_intent)

        if pred_action == true_action:
            correct_action += 1

        if pred_resource == true_resource:
            correct_resource += 1

        if pred_action == true_action and pred_resource == true_resource:
            correct_joint += 1

    N = len(pred_intents)

    print("\nSemantic Evaluation")
    print("Action Accuracy:", correct_action / N)
    print("Resource Accuracy:", correct_resource / N)
    print("Joint Accuracy:", correct_joint / N)

    tool_calls = sum(requires_tool(i) for i in pred_intents)
    no_tool = len(pred_intents) - tool_calls

    print("\nTool Decision")
    print("Tool Calls:", tool_calls)
    print("Chat Only:", no_tool)

# 9 semantic evaluation
"""
correct_action = 0
correct_resource = 0
correct_joint = 0

for i, pred_intent in enumerate(pred_intents):

    true_intent = test_raw[i]["intent"]

    pred_action, pred_resource = semantic_abstraction(pred_intent)
    true_action, true_resource = semantic_abstraction(true_intent)

    if pred_action == true_action:
        correct_action += 1

    if pred_resource == true_resource:
        correct_resource += 1

    if pred_action == true_action and pred_resource == true_resource:
        correct_joint += 1


N = len(pred_intents)

print("\nSemantic Evaluation")
print("Action Accuracy:", correct_action / N)
print("Resource Accuracy:", correct_resource / N)
print("Joint Accuracy:", correct_joint / N)


# 10 tool invocation evaluation
tool_calls = 0
no_tool = 0

for intent in pred_intents:

    if requires_tool(intent):
        tool_calls += 1
    else:
        no_tool += 1

print("\nTool Decision")
print("Tool Calls:", tool_calls)
print("Chat Only:", no_tool)
"""