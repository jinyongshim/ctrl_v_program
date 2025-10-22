"""
CTRL_V_Viva - 붙여넣기 컨트롤러
순차적 붙여넣기 기능을 관리하고 제어하는 모듈
"""

import pyperclip
import time
import threading
from typing import List, Dict, Any, Tuple
from enum import Enum
from PyQt6.QtCore import QObject, pyqtSignal, QTimer


class PasteDirection(Enum):
    """붙여넣기 방향"""
    HORIZONTAL = "horizontal"  # 가로 (행 우선)
    VERTICAL = "vertical"      # 세로 (열 우선)


class AfterPasteAction(Enum):
    """붙여넣기 후 동작"""
    NONE = "none"      # 아무 작업 안함
    TAB = "tab"        # Tab 키 입력
    ENTER = "enter"    # Enter 키 입력


class PasteController(QObject):
    """순차적 붙여넣기 컨트롤러"""
    
    # 시그널 정의
    paste_completed = pyqtSignal(int, str)  # 붙여넣기 완료 (인덱스, 데이터)
    paste_failed = pyqtSignal(int, str)     # 붙여넣기 실패 (인덱스, 오류메시지)
    sequence_completed = pyqtSignal()       # 모든 붙여넣기 완료
    position_changed = pyqtSignal(int, int) # 위치 변경됨 (행, 열)
    status_changed = pyqtSignal(str)        # 상태 변경됨
    
    def __init__(self):
        super().__init__()
        
        # 데이터 저장
        self.data_sequence: List[str] = []  # 순차 붙여넣기할 데이터
        self.grid_data: List[List[str]] = []  # 원본 그리드 데이터
        self.headers: List[str] = []
        
        # 현재 상태
        self.current_index = 0
        self.current_position = {"row": 0, "col": 0}
        self.is_active = False
        self.is_completed = False
        
        # 설정
        self.direction = PasteDirection.HORIZONTAL
        self.after_paste_action = AfterPasteAction.NONE
        self.delay_ms = 5
        self.after_paste_delay_ms = 5  # 붙여넣기 후 동작 딜레이
        
        
        # 통계
        self.statistics = {
            "total_pastes": 0,
            "successful_pastes": 0,
            "failed_pastes": 0,
            "start_time": None,
            "last_paste_time": None,
            "average_paste_interval": 0.0
        }
        
        # 스레드 안전성
        self.lock = threading.Lock()
        
        # 타이머
        self.paste_timer = QTimer()
        self.paste_timer.setSingleShot(True)
        
        # 붙여넣기 후 동작 타이머
        self.after_paste_timer = QTimer()
        self.after_paste_timer.setSingleShot(True)
        self.after_paste_timer.timeout.connect(self._execute_after_paste_action_impl)
        
        # 임시 저장용
        self._pending_after_paste_action = None
    
    def set_data(self, grid_data: List[List[str]], headers: List[str], 
                 direction: PasteDirection = PasteDirection.HORIZONTAL,
                 start_row: int = 0, start_col: int = 0) -> bool:
        """
        붙여넣기할 데이터 설정
        
        Args:
            grid_data: 2차원 그리드 데이터
            headers: 헤더 목록
            direction: 붙여넣기 방향
            start_row: 시작 행
            start_col: 시작 열
            
        Returns:
            bool: 설정 성공 여부
        """
        try:
            print(f"[PASTE_CTRL] set_data 호출됨 - 그리드 크기: {len(grid_data)}x{len(grid_data[0]) if grid_data else 0}")
            print(f"[PASTE_CTRL] 방향: {direction}, 시작 위치: ({start_row}, {start_col})")
            
            with self.lock:
                self.grid_data = [row.copy() for row in grid_data]
                self.headers = headers.copy()
                self.direction = direction
                self.current_position = {"row": start_row, "col": start_col}
                
                # 순차 데이터 생성
                print("[PASTE_CTRL] 순차 데이터 생성 중...")
                self.data_sequence = self._generate_sequence_data()
                print(f"[PASTE_CTRL] 생성된 순차 데이터 개수: {len(self.data_sequence)}")
                
                if self.data_sequence:
                    print(f"[PASTE_CTRL] 첫 3개 데이터: {self.data_sequence[:3]}")
                
                # 상태 초기화 (is_active는 유지)
                self.current_index = 0
                # self.is_active = False  # 제거: 기존 활성 상태 유지
                self.is_completed = False
                
                # 통계 초기화
                self.statistics = {
                    "total_pastes": 0,
                    "successful_pastes": 0,
                    "failed_pastes": 0,
                    "start_time": None,
                    "last_paste_time": None,
                    "average_paste_interval": 0.0
                }
                
                print(f"데이터 설정 완료: {len(self.data_sequence)}개 항목, 방향: {direction.value}")
                self.status_changed.emit("준비됨")
                return True
                
        except Exception as e:
            print(f"데이터 설정 오류: {e}")
            return False
    
    def _generate_sequence_data(self) -> List[str]:
        """방향에 따른 순차 데이터 생성"""
        try:
            sequence = []
            start_row = self.current_position["row"]
            start_col = self.current_position["col"]
            
            if self.direction == PasteDirection.HORIZONTAL:
                # 가로 방향: 행별로 순차 진행
                for row_idx in range(start_row, len(self.grid_data)):
                    start_col_for_row = start_col if row_idx == start_row else 0
                    for col_idx in range(start_col_for_row, len(self.grid_data[row_idx])):
                        # 원본 데이터 완전 보존 - 어떤 변환도 하지 않음
                        original_cell_data = self.grid_data[row_idx][col_idx]
                        sequence.append(original_cell_data)

            elif self.direction == PasteDirection.VERTICAL:
                # 세로 방향: 열별로 순차 진행
                max_cols = max(len(row) for row in self.grid_data) if self.grid_data else 0
                for col_idx in range(start_col, max_cols):
                    start_row_for_col = start_row if col_idx == start_col else 0
                    for row_idx in range(start_row_for_col, len(self.grid_data)):
                        if col_idx < len(self.grid_data[row_idx]):
                            # 원본 데이터 완전 보존 - 어떤 변환도 하지 않음
                            original_cell_data = self.grid_data[row_idx][col_idx]
                            sequence.append(original_cell_data)
                        else:
                            sequence.append("")
            
            return sequence
            
        except Exception as e:
            print(f"순차 데이터 생성 오류: {e}")
            return []
    
    def start_sequence(self) -> bool:
        """
        순차 붙여넣기 시작
        
        Returns:
            bool: 시작 성공 여부
        """
        try:
            print(f"[PASTE_CTRL] start_sequence 호출됨")
            with self.lock:
                print(f"[PASTE_CTRL] 데이터 시퀀스 길이: {len(self.data_sequence)}")
                print(f"[PASTE_CTRL] 현재 활성 상태: {self.is_active}")
                
                if not self.data_sequence:
                    print("[PASTE_CTRL] 붙여넣기할 데이터가 없습니다.")
                    return False
                
                if self.is_active:
                    print("[PASTE_CTRL] 이미 진행 중이므로 재시작합니다.")
                    # 강제로 재시작하도록 수정
                
                # 시작
                self.is_active = True
                self.is_completed = False
                self.current_index = 0
                self.statistics["start_time"] = time.time()
                
                print(f"[PASTE_CTRL] 순차 붙여넣기 시작: {len(self.data_sequence)}개 항목")
                print(f"[PASTE_CTRL] 첫 번째 데이터: '{self.data_sequence[0] if self.data_sequence else 'None'}'")

                # 중요: 첫 번째 데이터를 클립보드에 명시적으로 설정 (전체 붙여넣기 버그 방지)
                if self.data_sequence:
                    first_data = self.data_sequence[0]
                    try:
                        display_data = str(first_data)[:50]
                        print(f"[PASTE_CTRL] 첫 번째 데이터를 클립보드에 설정: '{display_data}{'...' if len(str(first_data)) > 50 else ''}'")
                    except:
                        print(f"[PASTE_CTRL] 첫 번째 데이터를 클립보드에 설정: <로깅 오류>")

                    success = self._set_clipboard_single_data(first_data)
                    if success:
                        print(f"[PASTE_CTRL] 첫 번째 데이터 클립보드 설정 성공 (모든 형식 제거됨)")
                    else:
                        print(f"[PASTE_CTRL] 첫 번째 데이터 클립보드 설정 실패 - 경고!")

                self.status_changed.emit("진행 중")
                return True
                
        except Exception as e:
            print(f"순차 붙여넣기 시작 오류: {e}")
            return False
    
    def stop_sequence(self) -> bool:
        """
        순차 붙여넣기 중지
        
        Returns:
            bool: 중지 성공 여부
        """
        try:
            with self.lock:
                if not self.is_active:
                    return True  # 이미 중지됨
                
                self.is_active = False
                
                print("순차 붙여넣기가 중지되었습니다.")
                self.status_changed.emit("중지됨")
                return True
                
        except Exception as e:
            print(f"순차 붙여넣기 중지 오류: {e}")
            return False
    
    def paste_next(self) -> bool:
        """
        사전 설정 방식 붙여넣기 처리
        현재 클립보드의 데이터가 붙여넣어지고, 다음 데이터를 클립보드에 사전 설정

        Returns:
            bool: 처리 성공 여부
        """
        print(f"[PASTE_CTRL] paste_next 시작 (사전 설정 방식)")

        try:
            print(f"[PASTE_CTRL] active={self.is_active}, index={self.current_index}/{len(self.data_sequence)}")

            if not self.is_active:
                print("[PASTE_CTRL] 비활성 상태이므로 처리 거부")
                return False

            if self.current_index >= len(self.data_sequence):
                # 모든 데이터 완료
                print("[PASTE_CTRL] 모든 데이터 완료, 시퀀스 종료")
                self._complete_sequence()
                return False

            # 현재 붙여넣어진 데이터 (이미 클립보드에 설정되어 있던 데이터)
            current_pasted_data = self.data_sequence[self.current_index]

            # Unicode-safe 로깅
            try:
                display_data = str(current_pasted_data).encode('utf-8', errors='ignore').decode('utf-8')[:50]
                print(f"[PASTE_CTRL] 현재 붙여넣어진 데이터: '{display_data}{'...' if len(str(current_pasted_data)) > 50 else ''}' (인덱스: {self.current_index})")
            except:
                print(f"[PASTE_CTRL] 현재 붙여넣어진 데이터: <로깅 오류> (인덱스: {self.current_index})")

            # 인덱스 증가 전의 값을 저장 (신호에 사용)
            completed_index = self.current_index

            # 인덱스 증가
            self.current_index += 1
            print(f"[PASTE_CTRL] 인덱스 증가 완료: {self.current_index}")

            # 다음 데이터를 클립보드에 사전 설정 (있는 경우에만)
            if self.current_index < len(self.data_sequence):
                next_data = self.data_sequence[self.current_index]
                print(f"[PASTE_CTRL] 다음 데이터 클립보드 사전 설정: '{next_data}'")
                success = self._set_clipboard_single_data(next_data)
                if success:
                    print(f"[PASTE_CTRL] 다음 데이터 클립보드 사전 설정 성공")
                else:
                    print(f"[PASTE_CTRL] 다음 데이터 클립보드 사전 설정 실패")
            else:
                print(f"[PASTE_CTRL] 마지막 데이터이므로 사전 설정하지 않음")

            # 통계 업데이트
            self.statistics["successful_pastes"] += 1
            self.statistics["total_pastes"] += 1

            # Unicode-safe 로깅
            try:
                display_data = str(current_pasted_data).encode('utf-8', errors='ignore').decode('utf-8')[:50]
                print(f"[PASTE_CTRL] 붙여넣기 완료: [{self.current_index}/{len(self.data_sequence)}] '{display_data}{'...' if len(str(current_pasted_data)) > 50 else ''}'")
            except:
                print(f"[PASTE_CTRL] 붙여넣기 완료: [{self.current_index}/{len(self.data_sequence)}] <로깅 오류>")

            # 붙여넣기 후 동작 실행 (비동기)
            self._schedule_after_paste_action()

            # 붙여넣기 완료 신호 발생
            self.paste_completed.emit(completed_index, current_pasted_data)
            try:
                display_data = str(current_pasted_data).encode('utf-8', errors='ignore').decode('utf-8')[:30]
                print(f"[PASTE_CTRL] paste_completed 신호 발생: index={completed_index}, data='{display_data}{'...' if len(str(current_pasted_data)) > 30 else ''}'")
            except:
                print(f"[PASTE_CTRL] paste_completed 신호 발생: index={completed_index}, data=<로깅 오류>")

            # 모든 데이터 완료 확인
            if self.current_index >= len(self.data_sequence):
                print("[PASTE_CTRL] 모든 항목 완료!")
                self.is_active = False
                self.is_completed = True
                self.sequence_completed.emit()
                print("[PASTE_CTRL] sequence_completed 신호 발생")

            return True
                
        except Exception as e:
            print(f"[PASTE_CTRL] paste_next 오류: {e}")
            return False
    
    def _paste_data(self, data: str) -> bool:
        """실제 클립보드 붙여넣기 실행 - 다중 방법 시도"""
        try:
            # Unicode-safe 로깅
            try:
                safe_data = data.encode('utf-8', errors='ignore').decode('utf-8')
                print(f"[PASTE_CTRL] 클립보드에 설정할 데이터: '{safe_data}'")
            except:
                print(f"[PASTE_CTRL] 클립보드에 설정할 데이터: <Unicode 오류>")
            
            # 방법 1: pyperclip 시도 (Unicode-safe)
            try:
                # Unicode 문자열을 안전하게 처리
                safe_data = data.encode('utf-8', errors='ignore').decode('utf-8')
                pyperclip.copy(safe_data)
                # 설정된 데이터 검증
                if pyperclip.paste() == safe_data:
                    print(f"[PASTE_CTRL] 클립보드 설정 완료 (pyperclip)")
                    return True
                else:
                    print(f"[PASTE_CTRL] pyperclip 검증 실패")
            except Exception as e:
                print(f"[PASTE_CTRL] pyperclip 실패: {e}")
            
            # 방법 2: Windows API를 이용한 클립보드 설정
            try:
                import ctypes
                from ctypes import wintypes
                
                # 클립보드 열기
                if ctypes.windll.user32.OpenClipboard(0):
                    # 클립보드 비우기
                    ctypes.windll.user32.EmptyClipboard()
                    
                    # 전역 메모리 할당 (Unicode-safe)
                    safe_data = data.encode('utf-8', errors='ignore').decode('utf-8')
                    data_bytes = safe_data.encode('utf-8')
                    hGlobal = ctypes.windll.kernel32.GlobalAlloc(0x0002, len(data_bytes) + 1)  # GMEM_MOVEABLE
                    
                    if hGlobal:
                        # 메모리에 데이터 복사
                        pchData = ctypes.windll.kernel32.GlobalLock(hGlobal)
                        ctypes.memmove(pchData, data_bytes, len(data_bytes))
                        ctypes.windll.kernel32.GlobalUnlock(hGlobal)
                        
                        # 클립보드에 설정
                        ctypes.windll.user32.SetClipboardData(1, hGlobal)  # CF_TEXT = 1
                        
                        print(f"[PASTE_CTRL] 클립보드 설정 완료 (Windows API)")
                        
                    # 클립보드 닫기
                    ctypes.windll.user32.CloseClipboard()
                    return True
                    
            except Exception as e:
                print(f"[PASTE_CTRL] Windows API 클립보드 실패: {e}")
            
            # 방법 3: tkinter를 이용한 클립보드 설정 (Unicode-safe)
            try:
                import tkinter as tk
                root = tk.Tk()
                root.withdraw()  # 윈도우 숨기기
                root.clipboard_clear()
                safe_data = data.encode('utf-8', errors='ignore').decode('utf-8')
                root.clipboard_append(safe_data)
                root.update()
                root.destroy()
                print(f"[PASTE_CTRL] 클립보드 설정 완료 (tkinter)")
                return True
            except Exception as e:
                print(f"[PASTE_CTRL] tkinter 클립보드 실패: {e}")
            
            print(f"[PASTE_CTRL] 모든 클립보드 설정 방법 실패")
            return False
            
        except Exception as e:
            print(f"클립보드 설정 오류: {e}")
            return False
    
    def _schedule_after_paste_action(self):
        """붙여넣기 후 동작 스케줄링 (비동기)"""
        try:
            print(f"[PASTE_CTRL] 붙여넣기 후 동작 스케줄링: {self.after_paste_action}")
            
            if self.after_paste_action == AfterPasteAction.NONE:
                print("[PASTE_CTRL] 붙여넣기 후 동작 없음")
                return
            
            # 현재 동작을 저장
            self._pending_after_paste_action = self.after_paste_action
            
            # 설정된 딜레이 후 실행
            self.after_paste_timer.start(self.after_paste_delay_ms)
            print(f"[PASTE_CTRL] {self.after_paste_delay_ms}ms 후 동작 실행 예약")
                
        except Exception as e:
            print(f"붙여넣기 후 동작 스케줄링 오류: {e}")
    
    def _execute_after_paste_action_impl(self):
        """붙여넣기 후 동작 실제 실행 (타이머 콜백)"""
        try:
            action = self._pending_after_paste_action
            if not action:
                return
                
            print(f"[PASTE_CTRL] 붙여넣기 후 동작 실행: {action}")
            
            if action == AfterPasteAction.TAB:
                print("[PASTE_CTRL] TAB 키 입력 실행 시작")
                success = self._send_key_input(0x09, "TAB")  # VK_TAB
                if success:
                    print("[PASTE_CTRL] TAB 키 입력 성공")
                else:
                    print("[PASTE_CTRL] TAB 키 입력 실패")
                
            elif action == AfterPasteAction.ENTER:
                print("[PASTE_CTRL] ENTER 키 입력 실행 시작")
                success = self._send_key_input(0x0D, "ENTER")  # VK_RETURN
                if success:
                    print("[PASTE_CTRL] ENTER 키 입력 성공")
                else:
                    print("[PASTE_CTRL] ENTER 키 입력 실패")
            
            print("[PASTE_CTRL] 붙여넣기 후 동작 완료")
            self._pending_after_paste_action = None
                
        except Exception as e:
            print(f"붙여넣기 후 동작 실행 오류: {e}")
            self._pending_after_paste_action = None
    
    def _send_key_input(self, vk_code: int, key_name: str) -> bool:
        """
        강화된 키 입력 전송
        
        Args:
            vk_code: Virtual Key Code
            key_name: 키 이름 (로깅용)
            
        Returns:
            bool: 성공 여부
        """
        import time
        
        # 방법 1: Windows SendInput API (가장 안정적)
        try:
            import ctypes
            from ctypes import wintypes, Structure, Union, sizeof, byref
            
            print(f"[KEY_INPUT] {key_name} 키 입력 시작 (Windows SendInput API)")
            
            # SendInput 구조체 정의
            class POINT(Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
                
            class MOUSEINPUT(Structure):
                _fields_ = [("dx", wintypes.LONG),
                           ("dy", wintypes.LONG),
                           ("mouseData", wintypes.DWORD),
                           ("dwFlags", wintypes.DWORD),
                           ("time", wintypes.DWORD),
                           ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]
                           
            class KEYBDINPUT(Structure):
                _fields_ = [("wVk", wintypes.WORD),
                           ("wScan", wintypes.WORD),
                           ("dwFlags", wintypes.DWORD),
                           ("time", wintypes.DWORD),
                           ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]
                           
            class HARDWAREINPUT(Structure):
                _fields_ = [("uMsg", wintypes.DWORD),
                           ("wParamL", wintypes.WORD),
                           ("wParamH", wintypes.WORD)]
                           
            class _INPUTunion(Union):
                _fields_ = [("mi", MOUSEINPUT),
                           ("ki", KEYBDINPUT),
                           ("hi", HARDWAREINPUT)]
                           
            class INPUT(Structure):
                _fields_ = [("type", wintypes.DWORD),
                           ("union", _INPUTunion)]
            
            # 먼저 모든 modifier key들 해제
            print(f"[KEY_INPUT] 모든 modifier 키 해제")
            self._release_all_modifier_keys()
            
            # INPUT 구조체 생성 (키 다운)
            input_down = INPUT()
            input_down.type = 1  # INPUT_KEYBOARD
            input_down.union.ki = KEYBDINPUT()
            input_down.union.ki.wVk = vk_code
            input_down.union.ki.wScan = 0
            input_down.union.ki.dwFlags = 0  # KEYEVENTF_KEYDOWN
            input_down.union.ki.time = 0
            input_down.union.ki.dwExtraInfo = None
            
            # INPUT 구조체 생성 (키 업)
            input_up = INPUT()
            input_up.type = 1  # INPUT_KEYBOARD
            input_up.union.ki = KEYBDINPUT()
            input_up.union.ki.wVk = vk_code
            input_up.union.ki.wScan = 0
            input_up.union.ki.dwFlags = 2  # KEYEVENTF_KEYUP
            input_up.union.ki.time = 0
            input_up.union.ki.dwExtraInfo = None
            
            # SendInput 호출
            user32 = ctypes.windll.user32
            
            # 키 다운
            result_down = user32.SendInput(1, byref(input_down), sizeof(INPUT))
            
            # 키 업
            result_up = user32.SendInput(1, byref(input_up), sizeof(INPUT))
            
            if result_down == 1 and result_up == 1:
                print(f"[KEY_INPUT] {key_name} 키 SendInput 성공")
                return True
            else:
                print(f"[KEY_INPUT] {key_name} 키 SendInput 실패: down={result_down}, up={result_up}")
                
        except Exception as e:
            print(f"[KEY_INPUT] SendInput API 실패: {e}")
        
        # 방법 2: keybd_event API (백업)
        try:
            print(f"[KEY_INPUT] {key_name} 키 입력 시도 (keybd_event API)")
            import ctypes
            
            # 모든 modifier key들 해제
            self._release_all_modifier_keys()
            
            # 키 다운/업
            ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)      # KEY DOWN
            ctypes.windll.user32.keybd_event(vk_code, 0, 0x0002, 0) # KEY UP
            
            print(f"[KEY_INPUT] {key_name} 키 keybd_event 완료")
            return True
            
        except Exception as e:
            print(f"[KEY_INPUT] keybd_event API 실패: {e}")
        
        # 방법 3: pyautogui (최후의 수단)
        try:
            print(f"[KEY_INPUT] {key_name} 키 입력 시도 (pyautogui)")
            import pyautogui
            
            # 키 입력
            if key_name == "TAB":
                pyautogui.press('tab')
            elif key_name == "ENTER":
                pyautogui.press('enter')
            
            print(f"[KEY_INPUT] {key_name} 키 pyautogui 완료")
            return True
            
        except Exception as e:
            print(f"[KEY_INPUT] pyautogui 실패: {e}")
        
        return False
    
    def _release_all_modifier_keys(self):
        """모든 modifier 키들을 해제"""
        try:
            import ctypes
            
            # 주요 modifier 키들의 VK 코드
            modifier_keys = [
                0x11,  # VK_CONTROL
                0xA2,  # VK_LCONTROL
                0xA3,  # VK_RCONTROL
                0x10,  # VK_SHIFT
                0xA0,  # VK_LSHIFT
                0xA1,  # VK_RSHIFT
                0x12,  # VK_MENU (Alt)
                0xA4,  # VK_LMENU
                0xA5,  # VK_RMENU
                0x5B,  # VK_LWIN
                0x5C,  # VK_RWIN
            ]
            
            for vk in modifier_keys:
                # 키가 눌려있는지 확인
                state = ctypes.windll.user32.GetAsyncKeyState(vk)
                if state & 0x8000:  # 키가 눌려있음
                    print(f"[KEY_RELEASE] Modifier key 0x{vk:02X} 해제")
                    ctypes.windll.user32.keybd_event(vk, 0, 0x0002, 0)  # KEY UP
                    
        except Exception as e:
            print(f"[KEY_RELEASE] Modifier 키 해제 오류: {e}")
    
    def _get_position_from_index(self, index: int) -> Tuple[int, int]:
        """인덱스로부터 그리드 위치 계산 (시작 위치 기준) - 올바른 버전"""
        try:
            start_row = self.current_position["row"]
            start_col = self.current_position["col"]

            print(f"[POSITION_CALC] 계산 시작: 인덱스={index}, 시작위치=({start_row}, {start_col}), 방향={self.direction.value}")

            if self.direction == PasteDirection.HORIZONTAL:
                # 가로 방향: 시작 위치에서 오른쪽으로 이동
                total_cols = len(self.grid_data[0]) if self.grid_data else 4

                # 단순한 방식: 인덱스 0 = 시작 위치
                result_row = start_row + (start_col + index) // total_cols
                result_col = (start_col + index) % total_cols

                print(f"[POSITION_CALC] 가로: 인덱스 {index} → 위치 ({result_row}, {result_col}) [시작({start_row},{start_col}) + {index}]")
                return (result_row, result_col)

            elif self.direction == PasteDirection.VERTICAL:
                # 세로 방향: 시작 위치에서 아래쪽으로 이동
                total_rows = len(self.grid_data) if self.grid_data else 10

                # 단순한 방식: 인덱스 0 = 시작 위치
                result_col = start_col + (start_row + index) // total_rows
                result_row = (start_row + index) % total_rows

                print(f"[POSITION_CALC] 세로: 인덱스 {index} → 위치 ({result_row}, {result_col}) [시작({start_row},{start_col}) + {index}]")
                return (result_row, result_col)

            print(f"[POSITION_CALC] 알 수 없는 방향, 시작 위치 반환: ({start_row}, {start_col})")
            return (start_row, start_col)

        except Exception as e:
            print(f"[POSITION_CALC] 위치 계산 오류: {e}")
            return (start_row, start_col)
    
    def _complete_sequence(self):
        """순차 붙여넣기 완료 처리"""
        try:
            self.is_active = False
            self.is_completed = True
            
            # 통계 계산
            if self.statistics["start_time"]:
                duration = time.time() - self.statistics["start_time"]
                if self.statistics["successful_pastes"] > 1:
                    self.statistics["average_paste_interval"] = (
                        duration / (self.statistics["successful_pastes"] - 1)
                    )
            
            print(f"순차 붙여넣기 완료! 성공: {self.statistics['successful_pastes']}/"
                  f"{self.statistics['total_pastes']}")
            
            self.sequence_completed.emit()
            self.status_changed.emit("완료")
            
        except Exception as e:
            print(f"완료 처리 오류: {e}")
    
    def set_direction(self, direction: PasteDirection, regenerate: bool = True):
        """붙여넣기 방향 설정 - 현재 위치 유지"""
        with self.lock:
            old_direction = self.direction
            self.direction = direction

            if regenerate and self.grid_data:
                # 현재 진행 중이고 인덱스가 있으면 현재 위치 계산
                if self.is_active and self.current_index > 0:
                    # 현재 붙여넣기가 완료된 위치 계산
                    current_pos = self._get_position_from_index(self.current_index - 1)
                    print(f"[DIRECTION_CHANGE] 현재 완료 위치: {current_pos}")

                    # 현재 완료된 위치를 그대로 새 시작점으로 사용 (다음 위치 계산하지 않음)
                    self.current_position = {"row": current_pos[0], "col": current_pos[1]}
                    print(f"[DIRECTION_CHANGE] 새 시작 위치: {self.current_position} (현재 완료 위치와 동일)")

                # 순차 데이터 재생성
                self.data_sequence = self._generate_sequence_data()

                # 진행 중이면 인덱스는 0으로 (새 위치부터 다시 시작)
                if self.is_active:
                    self.current_index = 0
                    print(f"[DIRECTION_CHANGE] 진행 중 방향 변경: {old_direction.value} → {direction.value}")
                    print(f"[DIRECTION_CHANGE] 새 데이터 시퀀스 길이: {len(self.data_sequence)}")
                else:
                    self.current_index = 0
                    print(f"[DIRECTION_CHANGE] 비활성 상태 방향 변경: {old_direction.value} → {direction.value}")

                print(f"방향 변경 완료: {direction.value}, 데이터 재생성됨")

                # 중요: 방향 변경 후 현재 위치의 셀 데이터를 클립보드에 설정
                if self.is_active and hasattr(self, 'grid_data') and self.grid_data:
                    current_row = self.current_position["row"]
                    current_col = self.current_position["col"]
                    if (0 <= current_row < len(self.grid_data) and
                        0 <= current_col < len(self.grid_data[current_row])):
                        current_cell_data = str(self.grid_data[current_row][current_col])
                        print(f"[DIRECTION_CHANGE] 현재 셀 ({current_row}, {current_col}) 데이터를 클립보드에 설정: '{current_cell_data}'")

                        try:
                            # 안전한 클립보드 설정 함수 사용 (EmptyClipboard 포함)
                            success = self._set_clipboard_single_data(current_cell_data)
                            if success:
                                print(f"[DIRECTION_CHANGE] 클립보드 설정 성공 (모든 형식 제거됨): '{current_cell_data}'")
                            else:
                                print(f"[DIRECTION_CHANGE] 클립보드 설정 실패")
                        except Exception as e:
                            print(f"[DIRECTION_CHANGE] 클립보드 설정 오류: {e}")
    
    def set_after_paste_action(self, action: AfterPasteAction):
        """붙여넣기 후 동작 설정"""
        self.after_paste_action = action
        print(f"붙여넣기 후 동작: {action.value}")
    
    def set_after_paste_delay(self, delay_ms: int):
        """붙여넣기 후 동작 딜레이 설정"""
        if delay_ms >= 1:
            self.after_paste_delay_ms = delay_ms
            print(f"붙여넣기 후 동작 딜레이: {delay_ms}ms")
    
    def set_start_position(self, row: int, col: int, regenerate: bool = True):
        """시작 위치 설정"""
        with self.lock:
            self.current_position = {"row": row, "col": col}
            
            if regenerate and self.grid_data:
                # 순차 데이터 재생성
                self.data_sequence = self._generate_sequence_data()
                self.current_index = 0
                print(f"시작 위치 변경: ({row}, {col}), 데이터 재생성됨")
                
                # 위치 변경 시그널
                self.position_changed.emit(row, col)
    
    def get_status(self) -> Dict[str, Any]:
        """현재 상태 반환"""
        with self.lock:
            # 현재 인덱스에 해당하는 실제 위치 계산
            if self.current_index > 0:
                # 이전에 완료된 인덱스의 위치를 계산
                actual_position = self._get_position_from_index(self.current_index - 1)
            else:
                # 아직 시작하지 않았으면 시작 위치
                actual_position = (self.current_position["row"], self.current_position["col"])
            
            return {
                "is_active": self.is_active,
                "is_completed": self.is_completed,
                "current_index": self.current_index,
                "total_items": len(self.data_sequence),
                "current_position": {"row": actual_position[0], "col": actual_position[1]},
                "direction": self.direction.value,
                "after_paste_action": self.after_paste_action.value,
                "statistics": self.statistics.copy()
            }
    
    def get_progress(self) -> float:
        """진행률 반환 (0.0 ~ 1.0)"""
        with self.lock:
            if not self.data_sequence:
                return 0.0
            return min(1.0, self.current_index / len(self.data_sequence))
    
    def get_remaining_count(self) -> int:
        """남은 항목 수 반환"""
        with self.lock:
            return max(0, len(self.data_sequence) - self.current_index)
    
    def reset(self):
        """붙여넣기 컨트롤러 초기화"""
        try:
            with self.lock:
                # 진행 중인 붙여넣기 중지
                self.is_active = False
                self.is_completed = False
                
                # 데이터 초기화
                self.data_sequence.clear()
                self.grid_data.clear()
                self.headers.clear()
                
                # 위치 및 인덱스 초기화
                self.current_index = 0
                self.current_position = {"row": 0, "col": 0}
                
                # 통계 초기화
                self.statistics = {
                    "total_pastes": 0,
                    "successful_pastes": 0,
                    "failed_pastes": 0,
                    "start_time": 0,
                    "last_paste_time": 0
                }
                
                print("붙여넣기 컨트롤러가 초기화되었습니다.")
                self.status_changed.emit("초기화됨")
                
        except Exception as e:
            print(f"붙여넣기 컨트롤러 초기화 오류: {e}")


    def _set_clipboard_single_data(self, data: str) -> bool:
        """클립보드에 단일 데이터 설정 (순차 붙여넣기용) - 최대 안정성 보장"""
        import time
        try:
            # 입력 데이터 검증 (None만 체크, 그 외 모든 데이터 허용)
            if data is None:
                print(f"[PASTE_CTRL] None 데이터 감지 - 빈 문자열로 처리")
                data = ""

            # 원본 데이터 완전 보존 - 어떤 변환도 하지 않음
            original_data = data

            # 클립보드 설정 전 대기 (안정성 향상)
            time.sleep(0.02)  # 20ms 대기

            # 다중 방법으로 클립보드 설정 시도 (총 5번까지 재시도)
            for attempt in range(5):
                success_methods = []

                try:
                    print(f"[PASTE_CTRL] 클립보드 설정 시도 {attempt + 1}/5")

                    # 방법 1: pyperclip (강화된 버전)
                    try:
                        # Unicode-safe 로깅만을 위한 처리 (실제 데이터는 변경하지 않음)
                        try:
                            display_data = str(original_data).encode('utf-8', errors='ignore').decode('utf-8')[:50]
                            print(f"[PASTE_CTRL] pyperclip으로 클립보드 설정: '{display_data}{'...' if len(str(original_data)) > 50 else ''}'")
                        except:
                            print(f"[PASTE_CTRL] pyperclip으로 클립보드 설정: <로깅 오류>")

                        # 클립보드 완전 초기화
                        pyperclip.copy("")
                        time.sleep(0.01)  # 10ms 대기

                        # 원본 데이터 설정
                        pyperclip.copy(original_data)
                        time.sleep(0.02)  # 20ms 대기 (안정성 향상)

                        # 검증 (3번까지 시도)
                        verification_success = False
                        for verify_attempt in range(3):
                            try:
                                pasted = pyperclip.paste()
                                if pasted == original_data:
                                    print(f"[PASTE_CTRL] pyperclip 성공 (검증 시도 {verify_attempt + 1})")
                                    success_methods.append("pyperclip")
                                    verification_success = True
                                    break
                                else:
                                    print(f"[PASTE_CTRL] pyperclip 검증 실패 (시도 {verify_attempt + 1})")
                                    time.sleep(0.01)
                            except:
                                print(f"[PASTE_CTRL] pyperclip 검증 오류 (시도 {verify_attempt + 1})")
                                time.sleep(0.01)

                        if not verification_success:
                            print(f"[PASTE_CTRL] pyperclip 최종 검증 실패")

                    except Exception as e:
                        print(f"[PASTE_CTRL] pyperclip 실패: {e}")

                    # 방법 2: Windows API (UTF-16 지원 - 웹 브라우저 호환성)
                    try:
                        import ctypes
                        from ctypes import wintypes

                        print(f"[PASTE_CTRL] Windows API (UTF-16)로 클립보드 설정")

                        # 클립보드 열기 (재시도 로직)
                        clipboard_opened = False
                        for open_attempt in range(3):
                            if ctypes.windll.user32.OpenClipboard(0):
                                clipboard_opened = True
                                break
                            else:
                                print(f"[PASTE_CTRL] 클립보드 열기 실패 (시도 {open_attempt + 1})")
                                time.sleep(0.01)

                        if clipboard_opened:
                            try:
                                # 클립보드 비우기
                                ctypes.windll.user32.EmptyClipboard()

                                # UTF-16 인코딩
                                unicode_data = str(original_data)
                                unicode_bytes = unicode_data.encode('utf-16le') + b'\x00\x00'  # null terminator

                                # 전역 메모리 할당
                                hGlobal = ctypes.windll.kernel32.GlobalAlloc(0x0002, len(unicode_bytes))  # GMEM_MOVEABLE

                                if hGlobal:
                                    # 메모리에 데이터 복사
                                    pchData = ctypes.windll.kernel32.GlobalLock(hGlobal)
                                    ctypes.memmove(pchData, unicode_bytes, len(unicode_bytes))
                                    ctypes.windll.kernel32.GlobalUnlock(hGlobal)

                                    # 클립보드에 UTF-16 형식으로 설정
                                    result = ctypes.windll.user32.SetClipboardData(13, hGlobal)  # CF_UNICODETEXT = 13

                                    if result:
                                        print(f"[PASTE_CTRL] Windows API (UTF-16) 성공")
                                        success_methods.append("windows_api_utf16")
                                    else:
                                        print(f"[PASTE_CTRL] Windows API (UTF-16) SetClipboardData 실패")
                                        # 실패 시 메모리 해제
                                        ctypes.windll.kernel32.GlobalFree(hGlobal)

                            finally:
                                # 클립보드 닫기
                                ctypes.windll.user32.CloseClipboard()
                        else:
                            print(f"[PASTE_CTRL] 클립보드 열기 완전 실패")

                    except Exception as e:
                        print(f"[PASTE_CTRL] Windows API (UTF-16) 실패: {e}")

                    # 방법 3: Windows API (ANSI 텍스트)
                    try:
                        import ctypes
                        from ctypes import wintypes

                        print(f"[PASTE_CTRL] Windows API (ANSI)로 클립보드 설정")

                        # 클립보드 열기 (재시도 로직)
                        clipboard_opened = False
                        for open_attempt in range(3):
                            if ctypes.windll.user32.OpenClipboard(0):
                                clipboard_opened = True
                                break
                            else:
                                time.sleep(0.01)

                        if clipboard_opened:
                            try:
                                # ANSI 인코딩
                                ansi_data = str(original_data).encode('cp1252', errors='replace').decode('cp1252')
                                ansi_bytes = ansi_data.encode('cp1252') + b'\x00'  # null terminator

                                # 전역 메모리 할당
                                hGlobal = ctypes.windll.kernel32.GlobalAlloc(0x0002, len(ansi_bytes))  # GMEM_MOVEABLE

                                if hGlobal:
                                    # 메모리에 데이터 복사
                                    pchData = ctypes.windll.kernel32.GlobalLock(hGlobal)
                                    ctypes.memmove(pchData, ansi_bytes, len(ansi_bytes))
                                    ctypes.windll.kernel32.GlobalUnlock(hGlobal)

                                    # 클립보드에 ANSI 형식으로 설정
                                    result = ctypes.windll.user32.SetClipboardData(1, hGlobal)  # CF_TEXT = 1

                                    if result:
                                        print(f"[PASTE_CTRL] Windows API (ANSI) 성공")
                                        success_methods.append("windows_api_ansi")
                                    else:
                                        print(f"[PASTE_CTRL] Windows API (ANSI) SetClipboardData 실패")
                                        # 실패 시 메모리 해제
                                        ctypes.windll.kernel32.GlobalFree(hGlobal)

                            finally:
                                # 클립보드 닫기
                                ctypes.windll.user32.CloseClipboard()

                    except Exception as e:
                        print(f"[PASTE_CTRL] Windows API (ANSI) 실패: {e}")

                    # 방법 4: tkinter (백업)
                    try:
                        import tkinter as tk

                        print(f"[PASTE_CTRL] tkinter로 클립보드 설정")
                        root = tk.Tk()
                        root.withdraw()  # 윈도우 숨기기
                        root.clipboard_clear()
                        root.clipboard_append(str(original_data))
                        root.update()
                        root.destroy()

                        print(f"[PASTE_CTRL] tkinter 성공")
                        success_methods.append("tkinter")

                    except Exception as e:
                        print(f"[PASTE_CTRL] tkinter 실패: {e}")

                    # 성공한 방법이 있는지 확인
                    if success_methods:
                        print(f"[PASTE_CTRL] 클립보드 설정 성공 (시도 {attempt + 1}) - 사용된 방법: {', '.join(success_methods)}")

                        # 최종 검증 (pyperclip로)
                        try:
                            time.sleep(0.01)  # 안정화 대기
                            final_check = pyperclip.paste()
                            if final_check == original_data:
                                print(f"[PASTE_CTRL] 최종 검증 성공")
                                return True
                            else:
                                print(f"[PASTE_CTRL] 최종 검증 실패, 재시도...")
                        except:
                            print(f"[PASTE_CTRL] 최종 검증 오류, 재시도...")

                    # 재시도 전 대기
                    if attempt < 4:  # 마지막 시도가 아니면
                        time.sleep(0.05 * (attempt + 1))  # 50ms, 100ms, 150ms, 200ms

                except Exception as e:
                    print(f"[PASTE_CTRL] 시도 {attempt + 1} 전체 오류: {e}")
                    time.sleep(0.05)

            # 모든 시도 실패
            print(f"[PASTE_CTRL] 모든 클립보드 설정 시도 실패")
            return False

        except Exception as e:
            print(f"[PASTE_CTRL] 클립보드 설정 전체 오류: {e}")
            return False


if __name__ == "__main__":
    controller = PasteController()
    test_data = [["A1", "B1"], ["A2", "B2"]]
    controller.set_data(test_data, ["열A", "열B"], PasteDirection.HORIZONTAL)
    print(f"테스트 데이터 설정 완료: {len(controller.data_sequence)}개 항목")