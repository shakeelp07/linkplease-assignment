$uvicorn = Start-Process python -ArgumentList "-m uvicorn main:app --port 8000" -PassThru -WindowStyle Hidden
$tasks = Start-Process python -ArgumentList "tasks.py" -PassThru -WindowStyle Hidden

Start-Sleep -Seconds 5

python local_test.py

Stop-Process -Id $uvicorn.Id -Force
Stop-Process -Id $tasks.Id -Force
