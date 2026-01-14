# Quick test of NLP-enabled Core Engine
# Run this after starting: python core/api.py

Write-Host "Testing NLP-Enabled Core Engine (api.py)" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

$baseUrl = "http://localhost:8001/api/v1"

# Test 1: Health Check
Write-Host "`n1. Health Check - Is NLP enabled?" -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "$baseUrl/../health" -Method Get
    Write-Host "Status: $($health.status)" -ForegroundColor Green
    Write-Host "NLP Enabled: $($health.nlp_enabled)" -ForegroundColor Green
    Write-Host "Model: $($health.model)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 2: Question without context
Write-Host "`n2. Question: 'Why is the sky blue?' (No context)" -ForegroundColor Yellow
try {
    $qaBody = @{
        question = "Why is the sky blue?"
    } | ConvertTo-Json

    $qaResult = Invoke-RestMethod -Uri "$baseUrl/qa" `
        -Method Post -ContentType "application/json" -Body $qaBody
    
    Write-Host "Answer: $($qaResult.answer)" -ForegroundColor Green
    Write-Host "Confidence: $($qaResult.confidence)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 3: Question with context
Write-Host "`n3. Question with Context" -ForegroundColor Yellow
try {
    $qaContextBody = @{
        question = "What causes the blue color?"
        context = "The sky appears blue because of Rayleigh scattering. When sunlight enters the atmosphere, blue light with shorter wavelengths scatters more than other colors. This scattered blue light reaches our eyes from all directions, making the sky appear blue."
    } | ConvertTo-Json

    $qaContextResult = Invoke-RestMethod -Uri "$baseUrl/qa" `
        -Method Post -ContentType "application/json" -Body $qaContextBody
    
    Write-Host "Answer: $($qaContextResult.answer)" -ForegroundColor Green
    Write-Host "Confidence: $($qaContextResult.confidence)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 4: Text embedding
Write-Host "`n4. Get Embedding for: 'machine learning'" -ForegroundColor Yellow
try {
    $embedBody = @{
        text = "What is machine learning?"
    } | ConvertTo-Json

    $embedResult = Invoke-RestMethod -Uri "$baseUrl/embed" `
        -Method Post -ContentType "application/json" -Body $embedBody
    
    Write-Host "Text: $($embedResult.text)" -ForegroundColor Green
    Write-Host "Embedding Dimension: $($embedResult.embedding_dim)" -ForegroundColor Green
    Write-Host "First 5 values: $($embedResult.embedding[0..4] -join ', ')" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 5: Natural language prediction
Write-Host "`n5. Predict with Text Input" -ForegroundColor Yellow
try {
    $predictBody = @{
        task_id = "test_nlp_001"
        input_data = "How to deploy applications to Kubernetes?"
    } | ConvertTo-Json

    $predictResult = Invoke-RestMethod -Uri "$baseUrl/predict" `
        -Method Post -ContentType "application/json" -Body $predictBody
    
    Write-Host "Task ID: $($predictResult.task_id)" -ForegroundColor Green
    Write-Host "Confidence: $($predictResult.confidence)" -ForegroundColor Green
    Write-Host "Execution Time: $($predictResult.execution_time)s" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 6: Still works with numerical data
Write-Host "`n6. Predict with Numerical Input (backward compatible)" -ForegroundColor Yellow
try {
    $numBody = @{
        task_id = "test_num_001"
        input_data = @{
            test_coverage = 0.85
            failed_tests = 2
            security_score = 0.95
        }
    } | ConvertTo-Json

    $numResult = Invoke-RestMethod -Uri "$baseUrl/predict" `
        -Method Post -ContentType "application/json" -Body $numBody
    
    Write-Host "Task ID: $($numResult.task_id)" -ForegroundColor Green
    Write-Host "Confidence: $($numResult.confidence)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

# Test 7: Statistics
Write-Host "`n7. Engine Statistics" -ForegroundColor Yellow
try {
    $stats = Invoke-RestMethod -Uri "$baseUrl/stats" -Method Get
    Write-Host "Model Version: $($stats.model_version)" -ForegroundColor Green
    Write-Host "Model Name: $($stats.model_name)" -ForegroundColor Green
    Write-Host "Total Predictions: $($stats.total_predictions)" -ForegroundColor Green
    Write-Host "Transformers Available: $($stats.transformers_available)" -ForegroundColor Green
    Write-Host "GPU Available: $($stats.gpu_available)" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}

Write-Host "`n================================" -ForegroundColor Cyan
Write-Host "Testing Complete!" -ForegroundColor Cyan
Write-Host "Access Swagger UI: http://localhost:8001/api/docs" -ForegroundColor Cyan
