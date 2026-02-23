# UPI Payment Backend - Setup Instructions

## Overview
This backend provides UPI payment integration for the SmartCampus Pro upgrade feature.

## Files Created
- `upi.js` - Node.js Express server for UPI payments
- `package.json` - Dependencies configuration

## Setup & Running

### 1. Install Dependencies
```
bash
cd Smart campus dashboard/backend
npm install
```

### 2. Start the UPI Backend
```
bash
node upi.js
```

The server will start on **port 5000**.

### 3. Configure UPI ID (Optional)
Edit `upi.js` to change the UPI ID:
```
javascript
const UPI_CONFIG = {
    upiID: "yourupiid@okaxis",  // Change this to your UPI ID
    name: "SmartCampus Pro",
    merchantCode: "SMARTCAMPUS"
};
```

## API Endpoints

### POST /create-upi
Creates a UPI payment link and QR code.

**Request:**
```
json
{
    "amount": 299,
    "plan": "monthly"
}
```

**Response:**
```
json
{
    "success": true,
    "upiLink": "upi://pay?pa=smartcampus@oksbi&pn=SmartCampus Pro...",
    "qrCode": "data:image/png;base64,...",
    "amount": 299,
    "plan": "monthly",
    "upiID": "smartcampus@oksbi",
    "merchantName": "SmartCampus Pro"
}
```

### GET /health
Health check endpoint.

## Frontend Connection

The frontend (`app.js`) automatically connects to the UPI backend at:
- **URL:** `http://localhost:5000`
- **Endpoint:** `/create-upi`

If the backend is not running, the frontend shows a **Demo Mode** with a simulated payment flow.

## Testing

### With Backend Running:
1. Click "🚀 Upgrade to Pro" in sidebar
2. Select a plan (Monthly ₹299 or Yearly ₹2499)
3. Click "Confirm Upgrade"
4. A payment modal with QR code appears
5. Scan QR with any UPI app or click "Open App"

### Without Backend (Demo Mode):
1. Click "🚀 Upgrade to Pro" in sidebar
2. Select a plan
3. Click "Confirm Upgrade"
4. Demo modal appears with "Simulate" button
5. Click "Simulate" to test the flow

## Troubleshooting

**CORS Error:**
- The backend includes CORS support
- If you encounter CORS issues, ensure both frontend and backend are running

**Connection Refused:**
- Make sure the UPI backend is running on port 5000
- Check that no other service is using port 5000

**UPI App Not Opening:**
- The `upi://` scheme works on mobile devices with UPI apps installed
- On desktop, you may need a mobile emulator or transfer the QR to your phone
