from ultralytics import YOLO
import torch
import cv2

def load_model(model_path):
    model = YOLO(model_path)
    if torch.cuda.is_available():
        model.to('cuda')
        print("Using GPU for YOLO inference")
    else:
        print("GPU not available; using CPU")
    return model

def perform_inference(model, frame):
    inference_size = (640, 360)
    img_resized = cv2.resize(frame, inference_size)
    results = model(img_resized, verbose=False, half=torch.cuda.is_available(), stream=True)
    scale_x = frame.shape[1] / inference_size[0]
    scale_y = frame.shape[0] / inference_size[1]
    return results, scale_x, scale_y