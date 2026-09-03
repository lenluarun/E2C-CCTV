from pptx import Presentation
from pptx.util import Pt

prs = Presentation('SIH2026-IDEA-Presentation-Format.pptx')

# SLIDE 1
s1 = prs.slides[0]
for shape in s1.shapes:
    if shape.has_text_frame and "Problem Statement ID" in shape.text:
        shape.text = (
            "Problem Statement ID: 26187\n\n"
            "Problem Statement Title: AI-Based Intelligent Video Analytics Platform for Border Surveillance using existing CCTV Infrastructure\n\n"
            "Theme: Blockchain & Cybersecurity / AI & Surveillance\n\n"
            "PS Category: Software\n\n"
            "Team ID: [Insert Team ID]\n\n"
            "Team Name: [Insert Team Name] (IBVAP)"
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(18)
    if shape.has_text_frame and "TITLE PAGE" in shape.text:
        shape.text = "IBVAP - Intelligent Border Video Analytics Platform"
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(32)
            p.font.bold = True

# SLIDE 2
s2 = prs.slides[1]
for shape in s2.shapes:
    if shape.has_text_frame and "Automated Blockchain" in shape.text:
        shape.text = "Idea / Proposed Solution"
    elif shape.has_text_frame and "Proposed Solution:" in shape.text:
        shape.text = (
            "Proposed Solution:\n"
            "Edge-to-Cloud platform powered by NVIDIA's LocateAnything (Vision-Language Model). "
            "It uses a single unified model to process RTSP streams from existing legacy CCTV cameras in real-time, executing tasks via natural language prompts.\n\n"
            "How it addresses the problem:\n"
            "• Hardware-Agnostic: Eliminates the need for expensive proprietary smart cameras.\n"
            "• Automated Monitoring: Prevents human fatigue by automating multi-object tracking, intrusion detection, and anomaly detection 24/7.\n\n"
            "Innovation and uniqueness:\n"
            "• Unified Architecture: Replaces complex pipelines (YOLO, OCR, FaceRec) with one model capable of zero-shot grounding, ANPR, and activity detection.\n"
            "• Parallel Box Decoding: Leverages LocateAnything's PBD to break the sequential decoding bottleneck, achieving high throughput (up to 12.7 BPS) for real-time video analytics on edge."
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(16)

# SLIDE 3
s3 = prs.slides[2]
for shape in s3.shapes:
    if shape.has_text_frame and "Technologies to be u" in shape.text:
        shape.text = (
            "Technologies to be used:\n"
            "• CV & AI/ML: NVIDIA LocateAnything (unified detection), ByteTRACK (tracking), OpenCV.\n"
            "• Media Streaming & Edge: GStreamer, FFmpeg, RTSP, TensorRT / ONNX Runtime.\n"
            "• Backend & Frontend: Python, FastAPI, React.js, TailwindCSS, Leaflet (GIS mapping).\n\n"
            "Methodology and Implementation:\n"
            "1. Ingestion: Capture H.264/H.265 RTSP video streams from BOP IP cameras via GStreamer.\n"
            "2. Inference: Feed frames to optimized LocateAnything model with text prompts (e.g., 'Locate humans', 'Read license plate').\n"
            "3. Tracking & Geofencing: Apply ByteTRACK to bounding boxes to map trajectories. Trigger virtual tripwires on polygon breach.\n"
            "4. Output & Alerts: Push zero-latency alerts to the Command Centre (CCC) dashboard via WebSockets."
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(16)

# SLIDE 4
s4 = prs.slides[3]
for shape in s4.shapes:
    if shape.has_text_frame and "Analysis of feasibil" in shape.text:
        shape.text = (
            "Analysis of feasibility:\n"
            "• LocateAnything's Hybrid Mode provides high-precision localization with fast throughput, making real-time edge deployment on mini-PCs viable.\n"
            "• Seamlessly retrofits onto existing CCTV networks via standard ONVIF/RTSP protocols.\n\n"
            "Potential challenges and risks:\n"
            "• Running heavy Vision-Language Models on resource-constrained edge nodes (local BOP servers).\n"
            "• Accuracy degradation in severe weather or near-total darkness.\n\n"
            "Strategies for overcoming challenges:\n"
            "• Employ NVIDIA TensorRT and INT8 quantization to drastically compress and accelerate the model for edge devices (e.g., Jetson Orin).\n"
            "• Integrate low-light image enhancement preprocessing and utilize thermal/IR feeds where available."
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(16)

# SLIDE 5
s5 = prs.slides[4]
for shape in s5.shapes:
    if shape.has_text_frame and "Potential impact on" in shape.text:
        shape.text = (
            "Potential impact on target audience:\n"
            "Provides Sashastra Seema Bal (SSB) and border forces with an automated, 24/7 intelligent situational awareness system, drastically improving mission readiness.\n\n"
            "Benefits of the solution:\n"
            "• Operational Excellence: Generates zero-latency breach alerts and visual evidence, eliminating blind spots and human observation errors.\n"
            "• Economic Scale: Massively reduces CAPEX and OPEX by utilizing legacy infrastructure and consolidating multiple specialized analytics into a single stack.\n"
            "• Mission Flexibility: The prompt-based nature of the model allows commanders to instantly add new detection rules (e.g., 'Locate drones') without retraining."
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(16)

# SLIDE 6
s6 = prs.slides[5]
for shape in s6.shapes:
    if shape.has_text_frame and "Mathematical Theory:" in shape.text:
        shape.text = (
            "Mathematical Theory & Models:\n"
            "• 'LocateAnything: Fast and High-Quality Vision-Language Grounding with Parallel Box Decoding' (NVIDIA, 2026).\n\n"
            "Algorithms:\n"
            "• Parallel Box Decoding (PBD), Multi-Token Prediction (MTP) for bounding boxes.\n"
            "• DeepSORT / ByteTRACK for temporal association and object tracking.\n\n"
            "Operational Guidelines:\n"
            "• Ministry of Home Affairs (MHA) border surveillance frameworks and C4ISR/C2 integration standards.\n\n"
            "Data Schemas:\n"
            "• RTSP/ONVIF streaming protocols and standard H.264/H.265 video encoding schemas."
        )
        for p in shape.text_frame.paragraphs:
            p.font.size = Pt(16)

prs.save('SIH2026-IBVAP-Presentation.pptx')
print("Successfully created SIH2026-IBVAP-Presentation.pptx")
