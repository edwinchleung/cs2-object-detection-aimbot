def get_enemy_detections(detections, scale_x, scale_y, player_team):
    heads = []
    bodies = []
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
                box_orig = (x1_orig, y1_orig, x2_orig, y2_orig)
                if player_team == 'ct' and label in ['t_head', 't_body']:
                    if label == 't_head':
                        heads.append(box_orig)
                    elif label == 't_body':
                        bodies.append(box_orig)
                elif player_team == 't' and label in ['ct_head', 'ct_body']:
                    if label == 'ct_head':
                        heads.append(box_orig)
                    elif label == 'ct_body':
                        bodies.append(box_orig)
                elif label in ['t_head', 't_body', 'ct_head', 'ct_body']:
                    if label == 't_head':
                        heads.append(box_orig)
                    elif label == 't_body':
                        bodies.append(box_orig)
                    elif label == 'ct_head':
                        heads.append(box_orig)
                    elif label == 'ct_body':
                        bodies.append(box_orig)

    return heads, bodies