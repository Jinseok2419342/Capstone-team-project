# 라즈베리파이 새로 설치하기

집 2.4GHz 와이파이로 합니다. 컴퓨터도 **같은 공유기**에 연결하세요. 명령은 컴퓨터의 PowerShell(맥은 터미널)에 붙여 넣습니다.

## 1. 카드에 OS 넣기

[Raspberry Pi Imager](https://www.raspberrypi.com/software/) 최신 버전에서 **Raspberry Pi 4** → **Raspberry Pi OS Lite (64-bit)**(`Raspberry Pi OS (other)` 안에 있음) → 메모리 카드를 고르고, 설정에 아래를 넣은 뒤 씁니다. 카드 내용은 모두 지워집니다.

| 항목 | 값 |
|---|---|
| 호스트 이름 | `refound-pi` |
| 시간대 | `Asia/Seoul` |
| 사용자 이름 | `refound` |
| 비밀번호 | 직접 정하고 적어 두기 |
| Wi-Fi | 집 2.4GHz 와이파이 이름과 비밀번호 |
| SSH | 켬(비밀번호 인증) |

## 2. 접속하기

카드와 카메라를 꽂고 Pi를 켠 뒤 5분 기다립니다.

```powershell
ssh-keygen -R refound-pi.local
```

```powershell
ssh refound@refound-pi.local
```

`yes`를 입력하고 1번에서 정한 비밀번호를 넣습니다. `refound@refound-pi:~ $`가 나오면 성공입니다. 이름을 못 찾으면 공유기 화면에서 Pi의 IP를 찾아 `refound-pi.local` 대신 씁니다.

## 3. 앱 설치하기

2번 창에 그대로 붙여 넣습니다. `Installation complete`가 나올 때까지 기다립니다.

```bash
sudo mkdir -p /opt/refound && curl -fL https://github.com/Jinseok2419342/Capstone-team-project/archive/refs/heads/claude/sharp-brahmagupta-550x7z.tar.gz | sudo tar -xz --no-same-owner --strip-components=1 --exclude='*/docs' --exclude='*/tests' -C /opt/refound && sudo bash /opt/refound/scripts/raspberry-pi/install.sh
```

## 4. Gemini 키 넣기

```bash
nano /opt/refound/.env
```

`GEMINI_API_KEY=` 뒤에 키를 붙여 넣고 `Ctrl+O` → `Enter` → `Ctrl+X`로 저장합니다. 이어서 실행합니다.

```bash
sudo systemctl restart refound.service; sleep 20; bash /opt/refound/scripts/raspberry-pi/check-system.sh
```

`Local checks passed`가 나오면 됩니다. **이 출력은 복사해서 Claude에게 주세요.**

## 5. 화면 열기

컴퓨터에서 **새 창**을 열어 실행하고, 창은 켜 둡니다.

```powershell
ssh -L 18000:127.0.0.1:8000 refound@refound-pi.local
```

브라우저에서 <http://127.0.0.1:18000>을 엽니다. 보관판을 비우고 **기준 화면 재설정**을 누른 뒤, 물건 하나를 놓아 이름이 붙으면 끝입니다.

막히면 화면에 나온 글자를 Claude에게 붙여 주세요(비밀번호와 키는 빼고). 다음은 [Pi 상태 측정](../paper/jpee/revision/PI_RESOURCE_MEASUREMENT.md)입니다.
