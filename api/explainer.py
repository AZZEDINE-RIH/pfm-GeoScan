# pfm/api/explainer.py

import cv2
import numpy as np
import base64
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.image import show_cam_on_image
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

# Quels pixels dans cette image ont fait augmenter le plus fort le score du Basalte ?". Il colore ces pixels en rouge/chaud.

def generate_gradcam_base64(model, input_tensor, visual_image, target_class_index):
    # 1. Définir la couche cible
    
    # --- ANCIEN CODE (ResNet50) ---
    # Pour ResNet, la dernière couche convolutive s'appelle layer4
    # target_layers = [model.layer4[-1]]
    
    # +++ NOUVEAU CODE (ConvNeXt-Tiny) +++
    # Pour ConvNeXt, on cible le dernier sous-bloc du dernier stage de caractéristiques
    target_layers = [model.features[-1][-1]]
    
    # 2. Initialiser l'outil Grad-CAM
    cam = GradCAM(model=model, target_layers=target_layers)
    
    # 3. Définir la cible (On veut voir pourquoi il a prédit CETTE roche)
    targets = [ClassifierOutputTarget(target_class_index)]
    
    # 4. Générer le masque thermique (valeurs entre 0 et 1)
    grayscale_cam = cam(input_tensor=input_tensor, targets=targets)[0, :]

    '''
    L'objet cam (qui contient le ConvNeXt) fait passer ton image à l'intérieur du réseau, 
    puis calcule mathématiquement les gradients en marche arrière depuis ta cible (ex: le Basalte).
    Le résultat, grayscale_cam, n'est pas encore une image colorée. 
    C'est une simple matrice (un tableau de nombres) de la taille de ton image.
    '''
    # Une valeur proche de 1.0 signifie : "Cette zone a énormément influencé la décision pour le Basalte.
    # Une valeur proche de 0.0 signifie : "Cette zone n'a servi à rien pour cette décision."
    
    # 5. Préparer l'image visuelle
    # L'image doit être au format Numpy, RGB, avec des pixels entre 0.0 et 1.0
    rgb_img = np.float32(visual_image) / 255.0
    


    # 6. Superposer la carte de chaleur sur l'image visuelle
    visualization = show_cam_on_image(rgb_img, grayscale_cam, use_rgb=True)
    
    '''
    C'est ici que les nombres se transforment en couleurs (la fameuse carte de chaleur rouge/bleue).
    La fonction show_cam_on_image prend le tableau de nombres (grayscale_cam) calculé juste au-dessus. 
    Elle applique une palette de couleurs standard (une colormap) par-dessus de l'image originale (rgb_img).
    '''
    # Les zones qui avaient un score de 1.0 sont coloriées en rouge intense (le "chaud").
    # Les zones qui avaient des scores moyens deviennent jaunes/vertes.
    # Les zones à 0.0 restent transparentes ou deviennent bleu foncé (le "froid").


    # 7. Convertir le résultat en Base64 pour l'envoi HTTP
    # OpenCV utilise BGR par défaut, on reconvertit
    vis_bgr = cv2.cvtColor(visualization, cv2.COLOR_RGB2BGR)
    _, buffer = cv2.imencode('.jpg', vis_bgr)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    
    return img_base64