# YuNet and Clipper attribution
The bundled face detector is the OpenCV Model Zoo YuNet March 2023 ONNX model,
obtained from the MIT-licensed Claude Clipping Tool checkout
(https://github.com/Plextrang/Claude-Video-Clipper, d0d0ec6def447998b951a26b447c89538888847f).
Upstream: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet.
The original model license is in YUNET-LICENSE.txt. SHA256:
8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4.
ReelVariants independently implements the shot-boundary/median-face approach and
credits Clipper for the inspiration. See ../../references/CLIPPER-LICENSE.txt.
No Clipper audio files, fonts or video examples are included.