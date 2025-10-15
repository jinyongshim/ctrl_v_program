"""
CTRL_V_Viva - 로깅 시스템
디버깅과 시스템 모니터링을 위한 로그 관리 모듈
"""

import os
import sys
import logging
import traceback
from datetime import datetime
from typing import Optional


class SystemLogger:
    """시스템 로거 클래스 (콘솔 출력만)"""
    
    def __init__(self):
        # 로거 설정
        self.logger = logging.getLogger("CTRL_V_Viva")
        self.logger.setLevel(logging.DEBUG)
        
        # 콘솔 핸들러만 사용
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # 포매터
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        
        # 핸들러 추가
        if not self.logger.handlers:
            self.logger.addHandler(console_handler)
    
    def debug(self, message: str, component: str = "SYSTEM"):
        """디버그 로그"""
        self.logger.debug(f"[{component}] {message}")
    
    def info(self, message: str, component: str = "SYSTEM"):
        """정보 로그"""
        self.logger.info(f"[{component}] {message}")
    
    def warning(self, message: str, component: str = "SYSTEM"):
        """경고 로그"""
        self.logger.warning(f"[{component}] {message}")
    
    def error(self, message: str, component: str = "SYSTEM", exception: Optional[Exception] = None):
        """오류 로그"""
        error_msg = f"[{component}] {message}"
        if exception:
            error_msg += f"\nException: {str(exception)}"
            error_msg += f"\nTraceback: {traceback.format_exc()}"
        self.logger.error(error_msg)
    
    def critical(self, message: str, component: str = "SYSTEM", exception: Optional[Exception] = None):
        """치명적 오류 로그"""
        error_msg = f"[{component}] {message}"
        if exception:
            error_msg += f"\nException: {str(exception)}"
            error_msg += f"\nTraceback: {traceback.format_exc()}"
        self.logger.critical(error_msg)
    
    def log_system_info(self):
        """시스템 정보 로깅"""
        import platform
        
        system_info = f"""
=== CTRL_V_Viva System Information ===
Python Version: {sys.version}
Platform: {platform.platform()}
Architecture: {platform.architecture()}
CPU Count: {os.cpu_count() if hasattr(os, 'cpu_count') else 'Unknown'}
Working Directory: {os.getcwd()}
========================================
"""
        self.info(system_info, "STARTUP")
    
    def log_component_status(self, component: str, status: str, details: str = ""):
        """컴포넌트 상태 로깅"""
        msg = f"{component} - {status}"
        if details:
            msg += f" - {details}"
        self.info(msg, "COMPONENT")
    


# 글로벌 로거 인스턴스
_system_logger: Optional[SystemLogger] = None


def get_logger() -> SystemLogger:
    """글로벌 로거 인스턴스 반환"""
    global _system_logger
    if _system_logger is None:
        _system_logger = SystemLogger()
    return _system_logger


def log_debug(message: str, component: str = "SYSTEM"):
    """디버그 로그 (글로벌 함수)"""
    get_logger().debug(message, component)


def log_info(message: str, component: str = "SYSTEM"):
    """정보 로그 (글로벌 함수)"""
    get_logger().info(message, component)


def log_warning(message: str, component: str = "SYSTEM"):
    """경고 로그 (글로벌 함수)"""
    get_logger().warning(message, component)


def log_error(message: str, component: str = "SYSTEM", exception: Optional[Exception] = None):
    """오류 로그 (글로벌 함수)"""
    get_logger().error(message, component, exception)


def log_critical(message: str, component: str = "SYSTEM", exception: Optional[Exception] = None):
    """치명적 오류 로그 (글로벌 함수)"""
    get_logger().critical(message, component, exception)


# 테스트 코드
if __name__ == "__main__":
    # 로거 테스트
    logger = SystemLogger()
    logger.log_system_info()
    
    logger.info("Test info message", "TEST")
    logger.warning("Test warning message", "TEST")
    logger.error("Test error message", "TEST")
    
    try:
        raise ValueError("Test exception")
    except Exception as e:
        logger.error("Test exception handling", "TEST", e)
    
    print("로그는 콘솔에만 출력됩니다.")