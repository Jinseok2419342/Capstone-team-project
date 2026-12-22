# 라즈베리파이 처음부터 다시 설치하기

2026-12-22에 노트북 핫스팟 방식에 맞춰 새로 썼습니다. **메모리 카드를 지우고 → OS를 넣고 → 앱을 설치**하는 순서이며 약 1시간 걸립니다(대부분 기다리는 시간). 기존 Pi를 그대로 쓸 때는 필요 없습니다. 평소 켜고 끄는 방법은 [핫스팟 실행·종료](WINDOWS_HOTSPOT_GUIDE.md)를 봅니다.

**준비물:** Raspberry Pi 4(2 GB)와 CSI 카메라, microSD 카드, 카드 리더기, Windows 노트북, 설치 파일 `refound-pi.tar.gz`

`refound-pi.tar.gz`는 Claude에게 만들어 달라고 하거나, 프로젝트 폴더의 PowerShell에서 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\raspberry-pi\package-for-pi.ps1 -Force`로 만듭니다(`dist` 폴더에 생김). API 키·DB·사진은 들어가지 않습니다.

## 1. 지우기 전에 확인 (카드가 이미 비었으면 2번으로)

카드를 지우면 Pi 안의 물품 기록·사진·API 키가 모두 사라지고 되돌릴 수 없습니다.

- **10/25 실험 원본 `paper-run-20261025-1512.zip`이 노트북에 있는지** 확인합니다. 논문 숫자의 근거입니다.
- **Gemini API 키**를 따로 보관하고 있는지 확인합니다. 없으면 Pi에 접속해 `nano /opt/refound/.env`에서 보고 안전한 곳에 옮기거나(나올 때 `Ctrl+X`), 설치할 때 새로 발급합니다. 키는 채팅에 붙이지 않습니다.
- Pi에서 `sudo shutdown -h now`를 실행하고, 초록 불이 멈추면 전원을 뽑고 카드를 꺼냅니다.

## 2. 카드에 OS 넣기 (노트북)

1. [Raspberry Pi Imager](https://www.raspberrypi.com/software/) **최신 버전**을 설치합니다. 예전 버전은 Wi-Fi·로그인 설정이 새 OS에 적용되지 않을 수 있으니 이미 있어도 새로 받습니다.
2. 카드를 꽂고 Imager에서 고릅니다.
   - 장치: **Raspberry Pi 4**
   - OS: **Raspberry Pi OS (other)** → **Raspberry Pi OS Lite (64-bit)**
   - 저장소: **방금 꽂은 microSD**(다른 디스크를 고르지 않도록 용량을 확인)
3. 설정(사용자 정의) 화면에 아래처럼 넣습니다.

   | 항목 | 값 |
   |---|---|
   | 호스트 이름 | `refound-pi` |
   | 지역 | 시간대 `Asia/Seoul`, Wi-Fi 국가를 묻는 칸이 있으면 `KR` |
   | 사용자 이름 | `refound` |
   | 비밀번호 | 직접 정함. 앞으로 계속 쓰므로 적어 둠 |
   | Wi-Fi 이름(SSID) | `ReFoundLaptop` |
   | Wi-Fi 비밀번호 | 노트북 모바일 핫스팟의 비밀번호 |
   | SSH | **켬**, 비밀번호 인증 |

4. 쓰기를 누르고, 검증까지 끝나면 카드를 빼서 Pi에 꽂습니다.

## 3. 처음 켜고 접속하기

1. 노트북을 인터넷에 연결하고 **`ReFoundLaptop` 모바일 핫스팟을 먼저 켭니다.** 대역을 고를 수 있으면 2.4GHz로 합니다.
2. 카메라 케이블을 확인하고 Pi 전원을 켭니다. 첫 부팅은 **약 5분** 기다립니다. 핫스팟의 ‘연결된 장치’에 Pi가 나타나면 됩니다.
3. 노트북에서 PowerShell을 열고 한 줄씩 실행합니다. 첫 줄은 예전 Pi의 접속 기록을 지우는 것입니다.

   ```powershell
   ssh-keygen -R refound-pi.local
   ```

   ```powershell
   ssh refound@refound-pi.local
   ```

   `yes/no`를 물으면 `yes`, 비밀번호는 2번에서 정한 것을 넣습니다(글자가 안 보이는 것이 정상). `refound@refound-pi:~ $`가 나오면 성공입니다.

이름으로 안 되면 ‘연결된 장치’에 나온 IP를 `refound-pi.local` 대신 씁니다. `REMOTE HOST IDENTIFICATION HAS CHANGED`가 나오면 `ssh-keygen -R 그_IP`를 한 번 실행합니다. 장치 목록에 Pi가 아예 없으면 Pi에 모니터와 키보드를 연결해 [Wi-Fi 복구](PI_MONITOR_WIFI_GUIDE.md)를 봅니다.

## 4. 앱 설치하기

1. **새 PowerShell 창**(노트북, `PS C:\...>`)에서 설치 파일을 보냅니다. 파일이 ‘다운로드’ 폴더에 있을 때의 명령입니다.

   ```powershell
   scp "$HOME\Downloads\refound-pi.tar.gz" refound@refound-pi.local:
   ```

2. **Pi에 로그인된 창**에서 아래 한 줄을 붙여 넣습니다. 비밀번호를 물으면 Pi 비밀번호를 넣습니다. 10~20분 걸립니다.

   ```bash
   sudo install -d -m 0755 /opt/refound && sudo tar -xzf ~/refound-pi.tar.gz -C /opt/refound && sudo bash /opt/refound/scripts/raspberry-pi/install.sh
   ```

   `Installation complete`가 나오면 성공입니다.

3. 카메라를 검사합니다. 서비스를 잠시 멈춰도 되는지 물으면 `y`를 입력합니다.

   ```bash
   sudo bash /opt/refound/scripts/raspberry-pi/check-camera.sh
   ```

   카메라를 못 찾으면 `sudo shutdown -h now`로 끄고 전원을 뽑은 뒤 케이블을 다시 꽂습니다.

## 5. API 키 넣기

```bash
nano /opt/refound/.env
```

`GEMINI_API_KEY=` 오른쪽에 키를 붙여 넣습니다. **논문 측정을 할 때는 `OPENAI_API_KEY=`를 비워 둡니다.** 그러면 10/25 실험과 같은 Gemini 3.5 Flash-Lite를 자동으로 씁니다. `Ctrl+O` → `Enter` → `Ctrl+X`로 저장하고 실행합니다.

```bash
sudo systemctl restart refound.service && sleep 20 && bash /opt/refound/scripts/raspberry-pi/check-system.sh
```

`Local checks passed`가 나오면 됩니다. **이 출력 전체를 Claude에게 주세요**(키는 나오지 않습니다). OS와 프로그램 버전을 논문 측정 조건으로 기록합니다.

## 6. 화면 열고 확인

Pi 창에서 `exit`로 나온 뒤, 노트북 PowerShell에서 평소의 접속 명령을 실행하고 창을 열어 둡니다.

```powershell
ssh -o ExitOnForwardFailure=yes -L 18000:127.0.0.1:8000 refound@refound-pi.local
```

브라우저에서 `http://127.0.0.1:18000`을 엽니다. 카메라와 보관판을 고정하고 빈 상태에서 **기준 화면 재설정**을 누른 다음, 물건 하나를 놓고(이름이 붙는지) → 옮기고(같은 번호인지) → 치워(회수되는지) 봅니다. 설정 화면의 값은 바꾸지 않습니다. 기본값이 10/25 실험과 같습니다.

이제 논문용 [Pi 상태 측정](../paper/jpee/revision/PI_RESOURCE_MEASUREMENT.md)을 하면 됩니다.

## 잘 안 될 때

나온 글자를 그대로 Claude에게 붙여 주세요(비밀번호·API 키는 빼고). 앱이 켜지지 않으면 이 출력도 함께 줍니다.

```bash
sudo journalctl -u refound.service -n 60 --no-pager
```

- 앱 라이브러리 버전은 `requirements-pi.txt`에 9/22 설치 때와 같게 고정했습니다. Pi에서 `pip install opencv-python`을 따로 하지 않습니다. OpenCV와 Picamera2는 OS의 것을 씁니다.
- Tailscale은 지금 방식에 필요 없습니다. 쓰게 되면 [상세 설치 가이드](RASPBERRY_PI_GUIDE.md#8-tailscale로-서로-다른-네트워크에서-접속하기)를 봅니다. 확인 항목 전체는 [실기 확인표](PI_ACCEPTANCE_CHECKLIST.md)에 있습니다.
