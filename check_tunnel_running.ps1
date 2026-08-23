$found = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -like '*tunnel_service.py*' }
if ($found) { exit 0 } else { exit 1 }
