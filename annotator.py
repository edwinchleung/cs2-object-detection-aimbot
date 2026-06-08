import cv2

def annotate_frame(frame, detections, scale_x, scale_y, target_data):
    labels = ["none", "ct_body", "ct_head", "t_body", "t_head"]
    for result in detections:
        for box in result.boxes:
            confidence = box.conf.item()
            class_id = int(box.cls.item())
            label = labels[class_id]
            if confidence > 0.5 or (confidence > 0.3 and label in ['t_head', 'ct_head']):
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                x1_orig = int(x1 * scale_x)
                y1_orig = int(y1 * scale_y)
                x2_orig = int(x2 * scale_x)
                y2_orig = int(y2 * scale_y)
                color = (0, 255, 0) if class_id in [1, 2] else (0, 0, 255)
                cv2.rectangle(frame, (x1_orig, y1_orig), (x2_orig, y2_orig), color, 1)
                cv2.putText(frame, f"{label} {confidence:.2f}", 
                            (x1_orig, y1_orig - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    if target_data and target_data[1]:
        cv2.circle(frame, (int(target_data[1][0]), int(target_data[1][1])), 5, (255, 0, 0), -1)
    
    return frame