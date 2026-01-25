#!/bin/bash

# FUTC Payment Verification - Integration Test Script
# =====================================================
# This script helps verify the complete integration of payment verification features

echo "🧪 FUTC Payment Verification - Integration Test"
echo "================================================"
echo ""

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test counter
TESTS_PASSED=0
TESTS_FAILED=0

# Function to print test result
test_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✅ PASS${NC}: $2"
        ((TESTS_PASSED++))
    else
        echo -e "${RED}❌ FAIL${NC}: $2"
        ((TESTS_FAILED++))
    fi
}

echo "1️⃣  BACKEND FILE CHECKS"
echo "----------------------"

# Check backend agents exist
if [ -f "agents/card_rag_agent.py" ]; then
    test_result 0 "agents/card_rag_agent.py exists"
else
    test_result 1 "agents/card_rag_agent.py exists"
fi

if [ -f "agents/face_verification_agent.py" ]; then
    test_result 0 "agents/face_verification_agent.py exists"
else
    test_result 1 "agents/face_verification_agent.py exists"
fi

# Check agent imports
echo ""
echo "Testing agent imports..."
python3 -c "from agents.card_rag_agent import get_card_agent; print('Card agent imported successfully')" 2>/dev/null
test_result $? "Card agent imports without errors"

python3 -c "from agents.face_verification_agent import get_face_agent; print('Face agent imported successfully')" 2>/dev/null
test_result $? "Face agent imports without errors"

echo ""
echo "2️⃣  FRONTEND FILE CHECKS"
echo "------------------------"

# Check CSS file
if [ -f "frontend/static/css/futc-advanced-payment.css" ]; then
    CSS_SIZE=$(wc -l < "frontend/static/css/futc-advanced-payment.css")
    test_result 0 "CSS file exists ($CSS_SIZE lines)"
else
    test_result 1 "CSS file exists"
fi

# Check JavaScript modules
if [ -f "frontend/static/js/futc-face-verification.js" ]; then
    JS_SIZE=$(wc -l < "frontend/static/js/futc-face-verification.js")
    test_result 0 "Face verification JS exists ($JS_SIZE lines)"
else
    test_result 1 "Face verification JS exists"
fi

if [ -f "frontend/static/js/futc-card-upload.js" ]; then
    JS_SIZE=$(wc -l < "frontend/static/js/futc-card-upload.js")
    test_result 0 "Card upload JS exists ($JS_SIZE lines)"
else
    test_result 1 "Card upload JS exists"
fi

if [ -f "frontend/static/js/futc-client.js" ]; then
    JS_SIZE=$(wc -l < "frontend/static/js/futc-client.js")
    test_result 0 "FUTC client JS exists ($JS_SIZE lines)"
else
    test_result 1 "FUTC client JS exists"
fi

echo ""
echo "3️⃣  JAVASCRIPT SYNTAX CHECKS"
echo "----------------------------"

# Check JavaScript syntax
for js_file in frontend/static/js/futc-*.js; do
    filename=$(basename "$js_file")
    node -c "$js_file" 2>/dev/null
    test_result $? "Syntax check: $filename"
done

echo ""
echo "4️⃣  INTEGRATION CHECKS"
echo "----------------------"

# Check if setupVerificationFlows method exists in futc-client.js
if grep -q "setupVerificationFlows" frontend/static/js/futc-client.js; then
    test_result 0 "setupVerificationFlows method exists in futc-client.js"
else
    test_result 1 "setupVerificationFlows method exists in futc-client.js"
fi

# Check if enablePayment method exists in futc-client.js
if grep -q "enablePayment" frontend/static/js/futc-client.js; then
    test_result 0 "enablePayment method exists in futc-client.js"
else
    test_result 1 "enablePayment method exists in futc-client.js"
fi

# Check if renderCheckoutModal was updated with verification UI
if grep -q "Step 1: Face Verification" frontend/static/js/futc-client.js; then
    test_result 0 "renderCheckoutModal updated with verification steps"
else
    test_result 1 "renderCheckoutModal updated with verification steps"
fi

# Check if FaceVerificationModule is instantiated in futc-client.js
if grep -q "new FaceVerificationModule()" frontend/static/js/futc-client.js; then
    test_result 0 "FaceVerificationModule instantiation found"
else
    test_result 1 "FaceVerificationModule instantiation found"
fi

# Check if CardUploadModule is instantiated in futc-client.js
if grep -q "new CardUploadModule()" frontend/static/js/futc-client.js; then
    test_result 0 "CardUploadModule instantiation found"
else
    test_result 1 "CardUploadModule instantiation found"
fi

echo ""
echo "5️⃣  HTML TEMPLATE CHECKS"
echo "------------------------"

# Check if futc_scripts.html includes new CSS and JS
if [ -f "frontend/templates/includes/futc_scripts.html" ]; then
    if grep -q "futc-advanced-payment.css" frontend/templates/includes/futc_scripts.html; then
        test_result 0 "CSS included in futc_scripts.html"
    else
        test_result 1 "CSS included in futc_scripts.html"
    fi
    
    if grep -q "futc-face-verification.js" frontend/templates/includes/futc_scripts.html; then
        test_result 0 "Face verification JS included in futc_scripts.html"
    else
        test_result 1 "Face verification JS included in futc_scripts.html"
    fi
    
    if grep -q "futc-card-upload.js" frontend/templates/includes/futc_scripts.html; then
        test_result 0 "Card upload JS included in futc_scripts.html"
    else
        test_result 1 "Card upload JS included in futc_scripts.html"
    fi
else
    test_result 1 "futc_scripts.html exists"
fi

echo ""
echo "6️⃣  API ROUTE CHECKS"
echo "--------------------"

# Check if verify-card route exists
if grep -q "/api/futc/payment/verify-card" backend/api/routes/futc_routes.py; then
    test_result 0 "verify-card API route registered"
else
    test_result 1 "verify-card API route registered"
fi

# Check if verify-face route exists
if grep -q "/api/futc/payment/verify-face" backend/api/routes/futc_routes.py; then
    test_result 0 "verify-face API route registered"
else
    test_result 1 "verify-face API route registered"
fi

# Check if routes import the agents
if grep -q "from agents.card_rag_agent import get_card_agent" backend/api/routes/futc_routes.py; then
    test_result 0 "Card agent imported in futc_routes.py"
else
    test_result 1 "Card agent imported in futc_routes.py"
fi

if grep -q "from agents.face_verification_agent import get_face_agent" backend/api/routes/futc_routes.py; then
    test_result 0 "Face agent imported in futc_routes.py"
else
    test_result 1 "Face agent imported in futc_routes.py"
fi

echo ""
echo "7️⃣  DOCUMENTATION CHECKS"
echo "------------------------"

if [ -f "PAYMENT_VERIFICATION_INTEGRATION.md" ]; then
    test_result 0 "Integration documentation exists"
else
    test_result 1 "Integration documentation exists"
fi

if [ -f "PAYMENT_FLOW_DIAGRAM.md" ]; then
    test_result 0 "Flow diagram documentation exists"
else
    test_result 1 "Flow diagram documentation exists"
fi

echo ""
echo "═══════════════════════════════════════"
echo "📊 TEST SUMMARY"
echo "═══════════════════════════════════════"
echo -e "${GREEN}✅ Passed: $TESTS_PASSED${NC}"
echo -e "${RED}❌ Failed: $TESTS_FAILED${NC}"
TOTAL=$((TESTS_PASSED + TESTS_FAILED))
echo "📈 Total:  $TOTAL"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 ALL TESTS PASSED! Integration is complete and ready for testing.${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Start Flask server: python backend/api/app.py"
    echo "2. Visit http://localhost:5001"
    echo "3. Test low friction flow (high-trust user)"
    echo "4. Test medium friction flow (face verification)"
    echo "5. Test high friction flow (face + card verification)"
    echo "6. Monitor agent logs at http://localhost:5001/agent-monitor"
    exit 0
else
    echo -e "${RED}⚠️  SOME TESTS FAILED. Please review the failures above.${NC}"
    exit 1
fi
