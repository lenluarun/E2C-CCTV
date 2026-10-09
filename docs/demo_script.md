# Demo Script for SIH Presentation

## 1. Setup Steps
1. Open terminal and run `start_project.sh`
2. Open browser to `http://localhost:5173`
3. Load the `Demo Video File` camera feed in the configuration.
4. Ensure the `balanced` model profile is selected.

## 2. Feature Walkthrough
- **Dashboard Overview:** Show the live camera feed and the real-time event ticker on the right panel.
- **Geofence Configuration:** Open the settings modal. Draw a new polygon on the screen representing a restricted zone.
- **Intrusion Detection:** Play the demo video where a person walks into the newly drawn zone. Watch the alert pop up instantly.
- **Loitering Detection:** Point out a person standing near the perimeter. After 10 seconds, show the system upgrading the alert from 'tracking' to 'loitering' (severity: medium).
- **Evidence Hashes:** Click on an alert in the history. Show the JSON metadata containing the SHA-256 hash that guarantees the image hasn't been photoshopped.

## 3. Talking Points for Each Capability
- **Edge-to-Cloud:** "This is running entirely locally right now. In a real deployment, this laptop represents an edge node at a remote outpost, sending only tiny metadata packets back to HQ, saving massive bandwidth."
- **LocateAnything:** "Our integration allows operators to specify custom queries on the fly without retraining the model."
- **Tamper-Proof Evidence:** "For legal and operational integrity, every snapshot is cryptographically hashed the millisecond it's captured."

## 4. FAQ Responses
- *Q: What happens if the internet goes down?*
  A: The edge node continues processing. Alerts are cached locally and synced to the cloud command center as soon as connection is restored.
- *Q: How does it handle bad weather?*
  A: We support IR/Thermal camera feeds directly. The YOLOv8 model is trained on diverse datasets, but for specific extreme environments, we can fine-tune the model easily.
- *Q: Is this violating privacy?*
  A: No. Face recognition is disabled by default. The system tracks generic 'persons' and 'vehicles' to protect perimeters, focusing on behavior rather than identity.
