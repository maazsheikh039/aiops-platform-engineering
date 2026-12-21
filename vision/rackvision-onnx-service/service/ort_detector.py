"""Framework-free YOLOv8 ONNX detector: Pillow + NumPy + onnxruntime only."""
import ast
import numpy as np
import onnxruntime as ort
from PIL import Image
from cvlab_utils import nms


class OrtDetector:
    def __init__(self, model_path, conf=0.25, iou=0.5, threads=0):
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(model_path, sess_options=so, providers=["CPUExecutionProvider"])
        inp = self.sess.get_inputs()[0]
        self.input_name, self.imgsz = inp.name, int(inp.shape[2])
        meta = self.sess.get_modelmeta().custom_metadata_map
        self.names = {int(k): v for k, v in ast.literal_eval(meta.get("names", "{}")).items()}
        self.conf, self.iou = conf, iou

    def letterbox(self, img):
        w, h = img.size
        r = min(self.imgsz / w, self.imgsz / h)
        nw, nh = int(round(w * r)), int(round(h * r))
        resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
        canvas = Image.new("RGB", (self.imgsz, self.imgsz), (114, 114, 114))
        left, top = (self.imgsz - nw) // 2, (self.imgsz - nh) // 2
        canvas.paste(resized, (left, top))
        return canvas, r, (left, top)

    def preprocess(self, img):
        canvas, r, pad = self.letterbox(img.convert("RGB"))
        x = np.asarray(canvas, dtype=np.float32) / 255.0
        return np.ascontiguousarray(x.transpose(2, 0, 1)[None]), r, pad

    def postprocess(self, out, r, pad, orig_w, orig_h):
        pred = out[0].T
        xywh, scores = pred[:, :4], pred[:, 4:]
        cls, conf = scores.argmax(1), scores.max(1)
        keep = conf >= self.conf
        xywh, cls, conf = xywh[keep], cls[keep], conf[keep]
        if conf.size == 0:
            return []
        xyxy = np.empty_like(xywh)
        xyxy[:, 0] = xywh[:, 0] - xywh[:, 2] / 2
        xyxy[:, 1] = xywh[:, 1] - xywh[:, 3] / 2
        xyxy[:, 2] = xywh[:, 0] + xywh[:, 2] / 2
        xyxy[:, 3] = xywh[:, 1] + xywh[:, 3] / 2
        xyxy[:, [0, 2]] -= pad[0]
        xyxy[:, [1, 3]] -= pad[1]
        xyxy /= r
        xyxy[:, [0, 2]] = xyxy[:, [0, 2]].clip(0, orig_w)
        xyxy[:, [1, 3]] = xyxy[:, [1, 3]].clip(0, orig_h)
        idx = nms(xyxy + cls[:, None] * 4096.0, conf, self.iou)
        return [
            {
                "class_id": int(cls[i]),
                "class_name": self.names.get(int(cls[i]), str(int(cls[i]))),
                "confidence": round(float(conf[i]), 4),
                "box": [round(float(v), 1) for v in xyxy[i]],
            }
            for i in idx
        ]

    def __call__(self, img):
        x, r, pad = self.preprocess(img)
        out = self.sess.run(None, {self.input_name: x})[0]
        return self.postprocess(out, r, pad, img.size[0], img.size[1])
