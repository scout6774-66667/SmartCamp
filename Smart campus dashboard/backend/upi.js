const express = require("express");
const qrcode = require("qrcode");
const cors = require("cors");
const app = express();

app.use(express.json());
app.use(cors());

// UPI Payment Configuration
const UPI_CONFIG = {
    upiID: "smartcampus@oksbi", 
    name: "SmartCampus Pro",
    merchantCode: "SMARTCAMPUS"
};

// Create UPI Payment Link
app.post("/create-upi", async (req, res) => {
    try {
        const { amount, plan } = req.body;

        if (!amount || !plan) {
            return res.status(400).json({
                success: false,
                message: "Amount and plan are required"
            });
        }

        // Generate UPI deep link
        const upiLink = 
            `upi://pay?pa=${UPI_CONFIG.upiID}` +
            `&pn=${encodeURIComponent(UPI_CONFIG.name)}` +
            `&am=${amount}` +
            `&cu=INR` +
            `&tn=${encodeURIComponent("SmartCampus Pro - " + plan + " Plan")}` +
            `&cu=INR`;

        // Generate QR Code
        const qrCodeDataUrl = await qrcode.toDataURL(upiLink, {
            width: 250,
            margin: 2,
            color: {
                dark: "#000000",
                light: "#ffffff"
            }
        });

        res.json({
            success: true,
            upiLink: upiLink,
            qrCode: qrCodeDataUrl,
            amount: amount,
            plan: plan,
            upiID: UPI_CONFIG.upiID,
            merchantName: UPI_CONFIG.name
        });

        console.log(`UPI Payment created: ${plan} - ₹${amount}`);

    } catch (error) {
        console.error("Error creating UPI payment:", error);
        res.status(500).json({
            success: false,
            message: "Failed to create payment link",
            error: error.message
        });
    }
});

// Health check endpoint
app.get("/health", (req, res) => {
    res.json({ status: "OK", service: "UPI Payment Gateway" });
});

const PORT = process.env.PORT || 5000;

app.listen(PORT, () => {
    console.log(`💳 UPI Payment Backend running on port ${PORT}`);
    console.log(`   UPI ID: ${UPI_CONFIG.upiID}`);
    console.log(`   Merchant: ${UPI_CONFIG.name}`);
});
