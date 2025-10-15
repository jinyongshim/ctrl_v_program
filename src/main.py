"""
CTRL_V_Viva - 메인 실행 파일
순차적 엑셀 데이터 붙여넣기 프로그램의 메인 엔트리 포인트
"""

import sys
import os
from pathlib import Path

# Windows 환경에서 UTF-8 인코딩 강제 설정
if sys.platform.startswith('win'):
    try:
        # PyInstaller 환경에서는 stdout/stderr 설정 스킵
        if not getattr(sys, 'frozen', False):
            # 개발 환경에서만 UTF-8 설정 적용
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
                sys.stderr.reconfigure(encoding='utf-8', errors='replace')
            else:
                # 예전 Python 버전 호환성
                import codecs
                sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, errors='replace')
                sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, errors='replace')
    except Exception:
        # 인코딩 설정 실패 시 무시하고 계속 진행
        pass

# PyInstaller용 경로 설정
if getattr(sys, 'frozen', False):
    # PyInstaller로 빌드된 실행 파일인 경우
    application_path = sys._MEIPASS
    sys.path.insert(0, application_path)
else:
    # 개발 환경에서 실행하는 경우
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow
from core.logger import get_logger, log_info, log_error, log_critical


def check_dependencies():
    """필요한 의존성 패키지 확인"""
    required_packages = [
        ("pyperclip", "클립보드 관리"),
        ("pynput", "키보드 감지"),
        ("PyQt6", "GUI 프레임워크")
    ]
    
    missing_packages = []
    
    for package, description in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(f"- {package}: {description}")
    
    if missing_packages:
        error_msg = "다음 필수 패키지가 설치되지 않았습니다:\n\n"
        error_msg += "\n".join(missing_packages)
        error_msg += "\n\n다음 명령어로 설치할 수 있습니다:\n"
        error_msg += "pip install pyperclip pynput PyQt6"
        
        print(error_msg)
        return False
    
    print("필수 패키지 확인 완료!")
    return True


def setup_application():
    """애플리케이션 초기 설정"""
    # PyQt6에서는 고해상도 디스플레이 지원이 자동으로 처리됨
    # ApplicationAttribute 설정이 필요하지 않음
    
    # 애플리케이션 생성
    app = QApplication(sys.argv)
    
    # 애플리케이션 정보 설정
    app.setApplicationName("CTRL_V_Viva")
    app.setApplicationDisplayName("CTRL_V_Viva (심진용)")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("심진용")
    
    
    return app


def show_startup_error(title: str, message: str):
    """시작 오류 메시지 표시"""
    try:
        app = QApplication(sys.argv)
        QMessageBox.critical(None, title, message)
        app.quit()
    except:
        print(f"오류: {title}\n{message}")


def main():
    """메인 실행 함수"""
    try:
        # 로깅 시스템 초기화
        logger = get_logger()
        logger.log_system_info()
        log_info("Starting CTRL_V_Viva application...", "STARTUP")
        
        # 의존성 확인
        log_info("Checking dependencies...", "STARTUP")
        if not check_dependencies():
            log_error("Dependency check failed", "STARTUP")
            show_startup_error(
                "의존성 오류",
                "필요한 패키지가 설치되지 않았습니다.\n콘솔 출력을 확인하고 requirements.txt를 설치해주세요."
            )
            return 1
        
        log_info("All dependencies verified successfully", "STARTUP")
        
        # 애플리케이션 설정
        log_info("Setting up QApplication...", "STARTUP")
        app = setup_application()
        
        # 메인 윈도우 생성
        try:
            log_info("Creating main window...", "STARTUP")
            main_window = MainWindow()
            log_info("Main window created successfully", "STARTUP")
            
            main_window.show()
            log_info("Main window displayed", "STARTUP")
            
            # 시작 메시지
            log_info("CTRL_V_Viva started successfully!", "STARTUP")
            log_info("Copy Excel data and click Import button to begin.", "STARTUP")
            
        except Exception as e:
            log_critical("Failed to create main window", "STARTUP", e)
            show_startup_error(
                "시작 오류",
                f"프로그램을 시작할 수 없습니다.\n\n오류 내용:\n{str(e)}"
            )
            return 1
        
        # 이벤트 루프 실행
        exit_code = app.exec()
        
        print("CTRL_V_Viva가 종료되었습니다.")
        return exit_code
        
    except KeyboardInterrupt:
        print("\n프로그램이 사용자에 의해 중단되었습니다.")
        return 0
        
    except Exception as e:
        show_startup_error(
            "치명적 오류",
            f"예기치 않은 오류가 발생했습니다.\n\n{str(e)}\n\n프로그램을 다시 시작해주세요."
        )
        return 1


if __name__ == "__main__":
    # 메인 함수 실행
    exit_code = main()
    sys.exit(exit_code)