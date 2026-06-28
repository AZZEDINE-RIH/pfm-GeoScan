import sys
from pathlib import Path

import streamlit as st
import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

ROOT = Path(__file__).resolve().parent
API_DIR = ROOT / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from knowledge_base import GEOLOGY_KNOWLEDGE

CLASSES = [
    "Basalt",
    "Clay",
    "Conglomerate",
    "Diatomite",
    "Shale-(Mudstone)",
    "Siliceous-sinter",
    "chert",
    "gypsum",
    "olivine-basalt",
]

MODEL_PATH = ROOT / "models" / "convnext_best.pth"


@st.cache_resource
def load_model():
    model = models.convnext_tiny()
    in_features = model.classifier[2].in_features
    model.classifier = nn.Sequential(
        nn.Flatten(1),
        nn.LayerNorm(in_features, eps=1e-6),
        nn.Dropout(p=0.4),
        nn.Linear(in_features, 512),
        nn.GELU(),
        nn.Dropout(p=0.3),
        nn.Linear(512, len(CLASSES)),
    )

    state_dict = torch.load(MODEL_PATH, map_location="cpu")
    model.load_state_dict(state_dict)
    model.eval()
    return model


@st.cache_data
def get_transform():
    return transforms.Compose(
        [
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )


def predict_image(model, image: Image.Image):
    transform = get_transform()
    tensor = transform(image).unsqueeze(0)

    with torch.no_grad():
        outputs = torch.softmax(model(tensor), dim=1)[0]

    scores = {cls: round(float(outputs[i]) * 100, 2) for i, cls in enumerate(CLASSES)}
    top_class = max(scores, key=scores.get)
    pedagogy = GEOLOGY_KNOWLEDGE.get(
        top_class,
        {
            "famille": "Non classifié",
            "description": "Information non disponible.",
            "criteres_visuels": "N/A",
        },
    )
    return scores, top_class, pedagogy


st.set_page_config(page_title="Rock Classifier", page_icon="🪨", layout="centered")
st.title("🪨 Rock image classifier")
st.write("Upload a rock sample image to get a geological prediction and explanation.")

model = load_model()

uploaded_file = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    image = Image.open(uploaded_file).convert("RGB")
    st.image(image, caption="Uploaded image", use_container_width=True)

    if st.button("Predict"):
        with st.spinner("Analyzing the image..."):
            scores, top_class, pedagogy = predict_image(model, image)

        st.success(f"Predicted rock: {top_class}")
        st.metric("Confidence", f"{scores[top_class]}%")

        st.subheader("Class probabilities")
        for cls, score in sorted(scores.items(), key=lambda item: item[1], reverse=True):
            st.write(f"- {cls}: {score}%")

        st.subheader("Geological explanation")
        st.write(f"Family: {pedagogy['famille']}")
        st.write(f"Description: {pedagogy['description']}")
        st.write(f"Visual criteria: {pedagogy['criteres_visuels']}")
