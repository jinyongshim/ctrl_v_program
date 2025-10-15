"""
CTRL_V_Viva - 키보드 후킹
글로벌 키보드 이벤트를 감지하여 Ctrl+V 입력을 처리하는 모듈
"""

import threading
import time
from typing import Callable, Optional, Set
from pynput import keyboard
from pynput.keyboard import Key, KeyCode
from PyQt6.QtCore import QObject, pyqtSignal
import pyperclip


class KeyboardHook(QObject):
    """키보드 후킹 클래스"""
    
    # 시그널 정의
    ctrl_v_pressed = pyqtSignal()  # Ctrl+V 감지됨
    ctrl_c_auto_import = pyqtSignal()  # Ctrl+C 자동 가져오기 실행됨
    hook_started = pyqtSignal()    # 후킹 시작됨
    hook_stopped = pyqtSignal()    # 후킹 중지됨
    hook_error = pyqtSignal(str)   # 후킹 오류 발생
    
    def __init__(self):
        super().__init__()
        
        # 키보드 리스너
        self.listener: Optional[keyboard.Listener] = None
        
        # 현재 눌려진 키들 추적
        self.pressed_keys: Set[Key] = set()
        
        # 후킹 상태
        self.is_active = False
        self.is_enabled = True  # 기능 활성화 여부
        
        # 키 조합 설정
        self.target_keys = {Key.ctrl_l, Key.ctrl_r}  # Ctrl 키들
        self.target_char = 'v'  # V 키
        
        # 딜레이 관련
        self.last_trigger_time = 0
        self.min_delay_ms = 5   # 기본 딜레이 (최소화)
        
        # 동시 입력 감지를 위한 추가 변수
        self.ctrl_pressed_time = 0
        self.v_pressed_time = 0
        self.combo_window_ms = 150  # 150ms 이내에 두 키가 모두 눌려야 조합으로 인식 (50ms → 150ms로 증가)
        self.combo_triggered = False  # 이미 트리거됐는지 확인
        
        # Ctrl 키 유지 상태 관련
        self.ctrl_held = False  # Ctrl 키가 계속 눌려있는지 추적
        self.last_v_trigger_time = 0  # 마지막 V 키 트리거 시간
        self.v_repeat_delay_ms = 10  # V 키 반복 입력 최소 간격 (10ms)
        
        # Ctrl+C 자동 가져오기 기능
        self.auto_import_enabled = False  # 자동 가져오기 기능 활성화 여부
        self.auto_import_count = 3  # 기본 연속 횟수 (3번)
        self.c_press_count = 0  # C키 연속 횟수 카운터
        self.c_press_timeout_ms = 1000  # C키 연속 입력 타임아웃 (1초)
        self.last_c_press_time = 0  # 마지막 C키 입력 시간
        self.ctrl_held = False  # Ctrl키가 눌려져 있는 상태인지
        self.last_clipboard_content = ""  # 마지막 클립보드 내용 (중복 방지용)
        
        # 스레드 안전성
        self.lock = threading.Lock()
    
    def start_hook(self) -> bool:
        """
        키보드 후킹 시작
        
        Returns:
            bool: 시작 성공 여부
        """
        try:
            if self.is_active:
                return True  # 이미 시작됨
            
            # 리스너 생성
            self.listener = keyboard.Listener(
                on_press=self._on_key_press,
                on_release=self._on_key_release,
                suppress=False  # 키 입력을 차단하지 않음 (동적으로 처리)
            )
            
            # 백그라운드에서 시작
            self.listener.start()
            
            self.is_active = True
            self.hook_started.emit()
            
            print("키보드 후킹이 시작되었습니다.")
            return True
            
        except Exception as e:
            error_msg = f"키보드 후킹 시작 오류: {e}"
            print(error_msg)
            self.hook_error.emit(error_msg)
            return False
    
    def stop_hook(self) -> bool:
        """
        키보드 후킹 중지
        
        Returns:
            bool: 중지 성공 여부
        """
        try:
            if not self.is_active:
                return True  # 이미 중지됨
            
            if self.listener:
                self.listener.stop()
                self.listener = None
            
            self.is_active = False
            self.pressed_keys.clear()
            self.hook_stopped.emit()
            
            print("키보드 후킹이 중지되었습니다.")
            return True
            
        except Exception as e:
            error_msg = f"키보드 후킹 중지 오류: {e}"
            print(error_msg)
            self.hook_error.emit(error_msg)
            return False
    
    def _on_key_press(self, key):
        """키 눌림 이벤트 처리"""
        try:
            with self.lock:
                current_time = time.time() * 1000  # 밀리초
                
                # 눌려진 키 추가
                self.pressed_keys.add(key)
                # Unicode-safe 로깅
                try:
                    key_str = str(key).encode('utf-8', errors='ignore').decode('utf-8')
                    print(f"키 눌림: {key_str}, 총 키: {len(self.pressed_keys)}")
                except:
                    print(f"키 눌림: <Unicode 오류>, 총 키: {len(self.pressed_keys)}")
                
                # Ctrl 키 감지
                if key in self.target_keys:
                    self.ctrl_pressed_time = current_time
                    self.combo_triggered = False  # 새로운 Ctrl 입력으로 리셋
                    self.ctrl_held = True  # Ctrl 키 눌림 상태로 설정
                    print(f"Ctrl 키 눌림: {key}, 시간: {current_time:.0f}")
                
                # C 키 감지 (자동 가져오기용)
                is_c_key = False
                if hasattr(key, 'char') and key.char and key.char.lower() == 'c':
                    is_c_key = True
                    print("C키 감지: 일반 문자 방식")
                elif hasattr(key, 'char') and key.char == '\x03':  # Ctrl+C 제어 문자
                    is_c_key = True
                    print("C키 감지: Ctrl+C 제어 문자 방식")
                elif hasattr(key, 'vk') and key.vk == 67:  # C키의 가상 키 코드
                    is_c_key = True
                    print("C키 감지: 가상 키 코드 방식")
                
                if is_c_key:
                    print(f"C 키 눌림: {key}, 시간: {current_time:.0f}")
                    self._handle_c_key(current_time)
                
                # V 키 감지 (여러 방식으로)
                is_v_key = False
                if hasattr(key, 'char') and key.char and key.char.lower() == 'v':
                    is_v_key = True
                    print("V키 감지: 일반 문자 방식")
                elif hasattr(key, 'char') and key.char == '\x16':
                    is_v_key = True
                    print("V키 감지: Ctrl+V 제어 문자 방식") 
                elif hasattr(key, 'vk') and key.vk == 86:
                    is_v_key = True
                    print("V키 감지: 가상 키 코드 방식")
                
                if is_v_key:
                    self.v_pressed_time = current_time
                    print(f"V 키 눌림: {key}, 시간: {current_time:.0f}")

                    # 동시 입력 체크
                    if self._is_simultaneous_ctrl_v(current_time):
                        self._handle_ctrl_v()
                
                # 현재 눌린 키들 표시 (디버깅용) - Unicode-safe
                key_names = []
                for k in self.pressed_keys:
                    try:
                        if hasattr(k, 'char') and k.char:
                            safe_char = k.char.encode('utf-8', errors='ignore').decode('utf-8')
                            key_names.append(f"'{safe_char}'")
                        else:
                            safe_key = str(k).encode('utf-8', errors='ignore').decode('utf-8')
                            key_names.append(safe_key)
                    except:
                        key_names.append("<Unicode 오류>")
                try:
                    print(f"현재 키들: {', '.join(key_names)}")
                except:
                    print(f"현재 키들: <로깅 Unicode 오류>")
                    
        except Exception as e:
            # Unicode-safe 에러 로깅
            try:
                error_str = str(e).encode('utf-8', errors='ignore').decode('utf-8')
                print(f"키 눌림 처리 오류: {error_str}")
            except:
                print(f"키 눌림 처리 오류: <Unicode 오류>")
    
    def _on_key_release(self, key):
        """키 떼어짐 이벤트 처리"""
        try:
            with self.lock:
                # 떼어진 키 제거
                self.pressed_keys.discard(key)
                
                # Ctrl 키가 떼어지면 조합 상태 리셋
                if key in self.target_keys:
                    self.combo_triggered = False
                    self.ctrl_held = False  # Ctrl 키 해제됨
                    self.c_press_count = 0  # C키 카운터 리셋
                    print(f"Ctrl 키 해제: {key}, C키 카운터 리셋")
                
        except Exception as e:
            # Unicode-safe 에러 로깅
            try:
                error_str = str(e).encode('utf-8', errors='ignore').decode('utf-8')
                print(f"키 떼어짐 처리 오류: {error_str}")
            except:
                print(f"키 떼어짐 처리 오류: <Unicode 오류>")
    
    def _is_simultaneous_ctrl_v(self, current_time: float) -> bool:
        """
        Ctrl과 V가 동시에 눌렸는지 확인 또는 Ctrl 유지 상태에서 V 반복 확인
        
        Args:
            current_time: 현재 시간 (밀리초)
            
        Returns:
            bool: 동시 입력 또는 반복 입력 여부
        """
        try:
            # Ctrl 키 중 하나가 현재 눌려있는지 확인
            ctrl_currently_pressed = any(key in self.pressed_keys for key in self.target_keys)
            
            if not ctrl_currently_pressed:
                return False
            
            # Ctrl 키가 계속 눌려있는 상태에서 V 키 반복 입력 처리
            if self.ctrl_held:
                # 마지막 V 트리거 이후 충분한 시간이 지났는지 확인
                time_since_last_v = current_time - self.last_v_trigger_time
                if time_since_last_v >= self.v_repeat_delay_ms:
                    print(f"Ctrl 유지 상태에서 V 키 반복! 간격: {time_since_last_v:.0f}ms")
                    self.last_v_trigger_time = current_time
                    return True
                else:
                    print(f"V 키 반복 너무 빠름 (무시): 간격: {time_since_last_v:.0f}ms (최소: {self.v_repeat_delay_ms}ms)")
                    return False
            
            # 이미 트리거됐으면 중복 방지 (첫 번째 동시 입력만)
            if self.combo_triggered:
                return False
            
            # 시간 차이 계산 (첫 번째 동시 입력)
            time_diff = abs(current_time - self.ctrl_pressed_time)
            
            # 150ms 이내에 두 키가 모두 눌렸는지 확인
            is_simultaneous = time_diff <= self.combo_window_ms
            
            if is_simultaneous:
                print(f"첫 번째 동시 입력 감지! 시간차: {time_diff:.0f}ms (허용: {self.combo_window_ms}ms)")
                self.combo_triggered = True  # 중복 방지 플래그 설정
                self.last_v_trigger_time = current_time  # V 키 트리거 시간 기록
                return True
            else:
                print(f"순차 입력 감지 (무시): 시간차: {time_diff:.0f}ms (허용: {self.combo_window_ms}ms)")
                return False
            
        except Exception as e:
            # Unicode-safe 에러 로깅
            try:
                error_str = str(e).encode('utf-8', errors='ignore').decode('utf-8')
                print(f"동시 입력 확인 오류: {error_str}")
            except:
                print(f"동시 입력 확인 오류: <Unicode 오류>")
            return False
    
    def _is_ctrl_v_combination(self) -> bool:
        """
        현재 눌린 키가 Ctrl+V 조합인지 확인 (레거시, 사용되지 않음)
        
        Returns:
            bool: Ctrl+V 조합 여부
        """
        return False  # 새로운 동시 입력 로직 사용
    
    def _handle_c_key(self, current_time: float):
        """C키 처리 (자동 가져오기 기능용)"""
        try:
            # 자동 가져오기 기능이 비활성화되어 있으면 무시
            if not self.auto_import_enabled:
                return
            
            # Ctrl키가 눌려져 있지 않으면 무시
            if not self.ctrl_held:
                return
            
            # 시간 초과 체크 (1초 이상 지나면 카운터 리셋)
            if current_time - self.last_c_press_time > self.c_press_timeout_ms:
                self.c_press_count = 0
                print(f"C키 카운터 리셋 (타임아웃): {current_time - self.last_c_press_time:.0f}ms")
            
            # C키 카운트 증가
            self.c_press_count += 1
            self.last_c_press_time = current_time
            
            print(f"Ctrl+C 감지 #{self.c_press_count}/{self.auto_import_count}")
            
            # 설정된 횟수에 도달했는지 확인
            if self.c_press_count >= self.auto_import_count:
                # 클립보드 내용 확인
                try:
                    current_clipboard = pyperclip.paste()
                    print(f"[DEBUG] 클립보드 확인 - 길이: {len(current_clipboard) if current_clipboard else 0}")
                    
                    # 클립보드 업데이트를 기다린 후 자동 가져오기 실행
                    if current_clipboard:
                        print(f"[AUTO_IMPORT] 클립보드 데이터 감지: '{current_clipboard[:50]}...' (길이: {len(current_clipboard)})")
                        
                        # 클립보드 업데이트를 위해 잠시 대기 (50ms)
                        import threading
                        def delayed_import():
                            import time
                            time.sleep(0.05)  # 50ms 대기
                            try:
                                # 최신 클립보드 데이터 다시 확인
                                fresh_clipboard = pyperclip.paste()
                                print(f"[AUTO_IMPORT] 최신 클립보드: '{fresh_clipboard[:50]}...' (길이: {len(fresh_clipboard) if fresh_clipboard else 0})")
                                print(f"[AUTO_IMPORT] 자동 가져오기 실행! (연속 {self.auto_import_count}회 Ctrl+C 감지)")
                                self.ctrl_c_auto_import.emit()
                                # 클립보드 내용 업데이트
                                self.last_clipboard_content = fresh_clipboard
                            except Exception as e:
                                print(f"[AUTO_IMPORT] 지연 실행 오류: {e}")
                                # 오류 시에도 실행 시도
                                self.ctrl_c_auto_import.emit()
                                self.last_clipboard_content = current_clipboard
                        
                        # 별도 스레드에서 지연 실행
                        threading.Thread(target=delayed_import, daemon=True).start()
                    else:
                        print(f"클립보드가 비어있음: 자동 가져오기 취소")
                        # 클립보드 내용 업데이트
                        self.last_clipboard_content = current_clipboard
                    
                except Exception as e:
                    # 인코딩 오류 처리
                    error_msg = str(e).replace('\U0001f3af', '[이모지]')
                    print(f"클립보드 확인 오류: {error_msg}")
                    # 오류가 발생해도 자동 가져오기 실행 (클립보드에 데이터가 있다고 가정)
                    print(f"오류 무시하고 자동 가져오기 실행 시도")
                    self.ctrl_c_auto_import.emit()
                
                # 카운터 리셋
                self.c_press_count = 0
            
        except Exception as e:
            print(f"C키 처리 오류: {e}")
    
    def _handle_ctrl_v(self):
        """Ctrl+V 조합 처리"""
        try:
            # 기능이 비활성화되어 있으면 무시
            if not self.is_enabled:
                return

            current_time = time.time() * 1000  # 밀리초

            # 딜레이 확인
            if current_time - self.last_trigger_time < self.min_delay_ms:
                return  # 딜레이 시간 내이므로 무시

            # 마지막 트리거 시간 업데이트
            self.last_trigger_time = current_time

            # 시그널 발생
            print(f"[HOOK] ctrl_v_pressed 시그널 발생 시도")
            self.ctrl_v_pressed.emit()
            print(f"[HOOK] ctrl_v_pressed 시그널 발생 완료")

            print(f"Ctrl+V 감지됨! (시간: {current_time:.0f}ms)")

        except Exception as e:
            # Unicode-safe 에러 로깅
            try:
                error_str = str(e).encode('utf-8', errors='ignore').decode('utf-8')
                print(f"Ctrl+V 처리 오류: {error_str}")
            except:
                print(f"Ctrl+V 처리 오류: <Unicode 오류>")
    
    def set_delay(self, delay_ms: int):
        """
        중복 입력 방지 딜레이 설정
        
        Args:
            delay_ms: 딜레이 시간 (밀리초)
        """
        if delay_ms >= 0:
            with self.lock:
                self.min_delay_ms = delay_ms
                print(f"키보드 후킹 딜레이가 {delay_ms}ms로 설정되었습니다.")
    
    def set_enabled(self, enabled: bool):
        """
        키보드 후킹 기능 활성화/비활성화
        
        Args:
            enabled: 활성화 여부
        """
        with self.lock:
            self.is_enabled = enabled
            if enabled:
                print("키보드 후킹 기능이 활성화되었습니다.")
            else:
                print("키보드 후킹 기능이 비활성화되었습니다.")
    
    def set_auto_import_enabled(self, enabled: bool):
        """
        자동 가져오기 기능 활성화/비활성화
        
        Args:
            enabled: 활성화 여부
        """
        with self.lock:
            self.auto_import_enabled = enabled
            if enabled:
                print(f"자동 가져오기 기능이 활성화되었습니다. (연속 {self.auto_import_count}회)")
                # 첫 실행시 클립보드 내용을 빈 상태로 초기화 (첫 복사 시 무조건 실행되도록)
                self.last_clipboard_content = ""
                self.c_press_count = 0  # 카운터 리셋
                print("[DEBUG] 클립보드 내용 초기화 완료 - 첫 복사 시 무조건 실행됩니다")
            else:
                print("자동 가져오기 기능이 비활성화되었습니다.")
                self.c_press_count = 0  # 카운터 리셋
    
    def set_auto_import_count(self, count: int):
        """
        자동 가져오기 연속 횟수 설정
        
        Args:
            count: 연속 횟수 (1~10)
        """
        if 1 <= count <= 10:
            with self.lock:
                self.auto_import_count = count
                self.c_press_count = 0  # 카운터 리셋
                print(f"자동 가져오기 연속 횟수가 {count}회로 설정되었습니다.")
        else:
            print(f"잘못된 연속 횟수: {count} (1~10 사이여야 함)")
    
    def get_status(self) -> dict:
        """
        현재 후킹 상태 반환
        
        Returns:
            dict: 상태 정보
        """
        with self.lock:
            return {
                "is_active": self.is_active,
                "is_enabled": self.is_enabled,
                "min_delay_ms": self.min_delay_ms,
                "pressed_keys_count": len(self.pressed_keys),
                "last_trigger_time": self.last_trigger_time,
                "auto_import_enabled": self.auto_import_enabled,
                "auto_import_count": self.auto_import_count,
                "c_press_count": self.c_press_count,
                "ctrl_held": self.ctrl_held
            }
    
    def __del__(self):
        """소멸자 - 후킹 정리"""
        try:
            self.stop_hook()
        except:
            pass


class KeyboardManager(QObject):
    """키보드 관리자 - 여러 후킹 기능을 통합 관리"""
    
    # 시그널 정의
    paste_requested = pyqtSignal()  # 붙여넣기 요청됨
    auto_import_requested = pyqtSignal()  # 자동 가져오기 요청됨
    manager_started = pyqtSignal()  # 관리자 시작됨
    manager_stopped = pyqtSignal()  # 관리자 중지됨
    
    def __init__(self):
        super().__init__()
        
        # 키보드 후크 생성
        self.keyboard_hook = KeyboardHook()
        
        # 시그널 연결
        self.keyboard_hook.ctrl_v_pressed.connect(self._on_ctrl_v_detected)
        self.keyboard_hook.ctrl_c_auto_import.connect(self._on_auto_import_detected)
        self.keyboard_hook.hook_started.connect(self._on_hook_started)
        self.keyboard_hook.hook_stopped.connect(self._on_hook_stopped)
        self.keyboard_hook.hook_error.connect(self._on_hook_error)
    
    def start(self, delay_ms: int = 100) -> bool:
        """
        키보드 관리자 시작
        
        Args:
            delay_ms: 중복 입력 방지 딜레이 (밀리초)
            
        Returns:
            bool: 시작 성공 여부
        """
        try:
            # 딜레이 설정
            self.keyboard_hook.set_delay(delay_ms)
            
            # 후킹 시작
            if self.keyboard_hook.start_hook():
                self.manager_started.emit()
                return True
            else:
                return False
                
        except Exception as e:
            print(f"키보드 관리자 시작 오류: {e}")
            return False
    
    def stop(self) -> bool:
        """
        키보드 관리자 중지
        
        Returns:
            bool: 중지 성공 여부
        """
        try:
            if self.keyboard_hook.stop_hook():
                self.manager_stopped.emit()
                return True
            else:
                return False
                
        except Exception as e:
            print(f"키보드 관리자 중지 오류: {e}")
            return False
    
    def set_enabled(self, enabled: bool):
        """기능 활성화/비활성화"""
        self.keyboard_hook.set_enabled(enabled)
    
    def set_delay(self, delay_ms: int):
        """딜레이 설정"""
        self.keyboard_hook.set_delay(delay_ms)
    
    def set_auto_import_enabled(self, enabled: bool):
        """자동 가져오기 기능 활성화/비활성화"""
        self.keyboard_hook.set_auto_import_enabled(enabled)
    
    def set_auto_import_count(self, count: int):
        """자동 가져오기 연속 횟수 설정"""
        self.keyboard_hook.set_auto_import_count(count)
    
    def get_status(self) -> dict:
        """상태 정보 반환"""
        hook_status = self.keyboard_hook.get_status()
        return {
            "keyboard_hook": hook_status,
            "manager_active": hook_status["is_active"]
        }
    
    def _on_ctrl_v_detected(self):
        """Ctrl+V 감지 시 처리"""
        print("[MANAGER] Ctrl+V 감지됨, paste_requested 시그널 발생")
        self.paste_requested.emit()
        print("[MANAGER] paste_requested 시그널 발생 완료")
    
    def _on_auto_import_detected(self):
        """자동 가져오기 감지 시 처리"""
        print("[MANAGER] 자동 가져오기 감지됨, auto_import_requested 시그널 발생")
        self.auto_import_requested.emit()
        print("[MANAGER] auto_import_requested 시그널 발생 완료")
    
    def _on_hook_started(self):
        """후킹 시작 시 처리"""
        print("키보드 후킹이 시작되었습니다.")
    
    def _on_hook_stopped(self):
        """후킹 중지 시 처리"""
        print("키보드 후킹이 중지되었습니다.")
    
    def _on_hook_error(self, error_msg: str):
        """후킹 오류 시 처리"""
        print(f"키보드 후킹 오류: {error_msg}")


# 테스트 코드
if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QTimer
    
    def test_keyboard_hook():
        """키보드 후킹 테스트"""
        app = QApplication(sys.argv)
        
        # 키보드 관리자 생성
        manager = KeyboardManager()
        
        # 테스트용 핸들러
        def on_paste_requested():
            print("🎯 붙여넣기 요청됨!")
        
        manager.paste_requested.connect(on_paste_requested)
        
        # 관리자 시작
        if manager.start(delay_ms=200):
            print("테스트 시작: Ctrl+V를 눌러보세요 (5초 후 종료)")
            
            # 5초 후 종료
            def stop_test():
                manager.stop()
                app.quit()
            
            QTimer.singleShot(5000, stop_test)
            
            return app.exec()
        else:
            print("키보드 후킹 시작 실패")
            return 1
    
    # 테스트 실행
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        sys.exit(test_keyboard_hook())