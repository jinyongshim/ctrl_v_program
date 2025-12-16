"""
CTRL_V_Viva - 클립보드 관리자
클립보드에서 엑셀 데이터를 가져오고 관리하는 모듈
"""

import pyperclip
# pandas는 사용하지 않으므로 제거됨
import io
from typing import List, Tuple, Optional, Any
from datetime import datetime


def safe_print(message: str, *args):
    """인코딩 안전 출력 함수"""
    try:
        if args:
            formatted_msg = message.format(*args)
        else:
            formatted_msg = message
        print(formatted_msg)
    except UnicodeEncodeError:
        # ASCII로 fallback
        safe_msg = message.encode('ascii', errors='replace').decode('ascii')
        print(safe_msg)
    except Exception as e:
        print(f"<출력 오류: {e}>")


def safe_repr(obj):
    """인코딩 안전 repr 함수"""
    try:
        return repr(obj)
    except UnicodeEncodeError:
        return f"<객체 타입: {type(obj).__name__}>"
    except Exception:
        return "<알 수 없는 객체>"


class ClipboardManager:
    """클립보드 데이터 관리 클래스"""
    
    def __init__(self):
        self.current_data: Optional[List[List[str]]] = None
        self.headers: List[str] = []
        self.rows: List[List[str]] = []
        self.data_source: str = ""
        self.last_update: Optional[datetime] = None
    
    def get_clipboard_data(self) -> bool:
        """
        클립보드에서 데이터를 가져와 파싱
        
        Returns:
            bool: 데이터 가져오기 성공 여부
        """
        import time
        
        # 최대 3번 시도
        for attempt in range(3):
            try:
                # 클립보드에서 텍스트 데이터 가져오기
                clipboard_text = pyperclip.paste()
                
                if not clipboard_text or not clipboard_text.strip():
                    if attempt < 2:  # 마지막 시도가 아니면 재시도
                        time.sleep(0.1)  # 100ms 대기
                        continue
                    return False
                
                # 데이터 파싱 시도
                if self._parse_clipboard_data(clipboard_text):
                    self.data_source = "clipboard"
                    self.last_update = datetime.now()
                    return True
                
                if attempt < 2:  # 마지막 시도가 아니면 재시도
                    time.sleep(0.1)  # 100ms 대기
                    continue
                    
                return False
                
            except Exception as e:
                safe_print(f"클립보드 데이터 가져오기 오류 (시도 {attempt + 1}/3): {e}")
                if attempt < 2:  # 마지막 시도가 아니면 재시도
                    time.sleep(0.1)  # 100ms 대기
                    continue
                return False
        
        return False
    
    def _parse_clipboard_data(self, text: str) -> bool:
        """
        클립보드 텍스트 데이터를 파싱
        
        Args:
            text: 클립보드에서 가져온 텍스트
            
        Returns:
            bool: 파싱 성공 여부
        """
        try:
            print(f"[CLIPBOARD_PARSE] 원본 데이터 분석 시작")
            print(f"[CLIPBOARD_PARSE] 탭 개수: {text.count(chr(9))}, 쉼표 개수: {text.count(',')}")
            
            # Excel에서 복사한 데이터는 항상 탭으로 구분됨 (최우선 처리)
            # 통화 서식의 쉼표와 구분하기 위해 탭이 하나라도 있으면 탭 구분자로 처리
            if '\t' in text:
                print(f"[CLIPBOARD_PARSE] 탭 구분 데이터로 파싱")
                return self._parse_tab_separated_data(text)
            
            # Excel 통화 서식 데이터 처리 (탭이 없고 쉼표만 있는 경우)
            elif ',' in text:
                print(f"[CLIPBOARD_PARSE] Excel 통화 서식 데이터로 감지됨 - 값만 추출 모드")
                return self._parse_excel_values_only(text)
            
            # 단순 텍스트 줄바꿈으로 구분된 데이터
            else:
                print(f"[CLIPBOARD_PARSE] 단순 줄바꿈 데이터로 파싱")
                return self._parse_line_separated_data(text)
                
        except Exception as e:
            safe_print(f"데이터 파싱 오류: {e}")
            return False
    
    def _parse_tab_separated_data(self, text: str) -> bool:
        """탭으로 구분된 데이터 파싱 (엑셀 복사 데이터)"""
        try:
            print(f"[TAB_PARSE] 탭 구분 파싱 시작")
            
            # 줄바꿈으로 행 분리
            lines = text.strip().split('\n')
            if not lines:
                return False
            
            print(f"[TAB_PARSE] 총 행 수: {len(lines)}")
            
            # 각 줄을 탭으로 분리하여 셀 데이터 생성
            parsed_rows = []
            max_cols = 0
            
            for i, line in enumerate(lines):
                # 탭으로 분리 (Excel에서 복사한 데이터는 탭으로만 구분됨)
                cells = line.split('\t')
                print(f"[TAB_PARSE] {i+1}행: {len(cells)}개 셀, 원본: {repr(line[:100])}")
                
                # 각 셀의 데이터 처리 (통화 서식 쉼표는 그대로 유지)
                processed_cells = []
                for j, cell in enumerate(cells):
                    # 앞뒤 공백 제거하되, 통화 서식 쉼표는 유지
                    clean_cell = cell.strip()
                    processed_cells.append(clean_cell)
                    
                    # 셀 내용 로깅 (처음 몇 개만) - 인코딩 안전 처리
                    if j < 3:  # 처음 3개 셀만 로깅
                        safe_cell = safe_repr(clean_cell)
                        safe_print(f"[TAB_PARSE] {i+1}행 {j+1}열: {safe_cell}")
                
                parsed_rows.append(processed_cells)
                max_cols = max(max_cols, len(processed_cells))
            
            # 모든 행의 열 수를 동일하게 맞추기
            for row in parsed_rows:
                while len(row) < max_cols:
                    row.append("")
            
            # 헤더와 데이터 분리 - 모든 데이터를 헤더 없이 처리
            # 행과 열이 모두 있는 경우 첫 번째 행도 데이터로 처리
            self.headers = [f"열{i+1}" for i in range(max_cols)]
            self.rows = parsed_rows
            
            self.current_data = self.rows
            return True
            
        except Exception as e:
            print(f"탭 구분 데이터 파싱 오류: {e}")
            return False
    
    def _parse_csv_data(self, text: str) -> bool:
        """CSV 형태 데이터 파싱"""
        try:
            # 간단한 CSV 파싱 (테스트용)
            lines = text.strip().split('\n')
            if not lines:
                return False
            
            # 첫 번째 줄을 헤더로 사용
            first_line_cells = lines[0].split(',')
            if self._has_header_row([cell.strip() for cell in first_line_cells]):
                self.headers = [cell.strip(' "') for cell in first_line_cells]
                data_lines = lines[1:]
            else:
                self.headers = [f"열{i+1}" for i in range(len(first_line_cells))]
                data_lines = lines
            
            # 데이터 파싱
            self.rows = []
            for line in data_lines:
                cells = [cell.strip(' "') for cell in line.split(',')]
                # 헤더 수에 맞게 조정
                while len(cells) < len(self.headers):
                    cells.append("")
                self.rows.append(cells[:len(self.headers)])
            
            self.current_data = self.rows
            return True
            
        except Exception as e:
            print(f"CSV 데이터 파싱 오류: {e}")
            return False
    
    def _parse_csv_data_smart(self, text: str) -> bool:
        """스마트 CSV 파싱 - 통화 서식 쉼표 자동 감지"""
        try:
            print(f"[SMART_CSV] 스마트 CSV 파싱 시작")
            
            lines = text.strip().split('\n')
            if not lines:
                return False
            
            print(f"[SMART_CSV] 총 행 수: {len(lines)}")
            
            # 각 줄을 분석하여 통화 서식 패턴 감지
            processed_rows = []
            max_cols = 0
            
            for i, line in enumerate(lines):
                print(f"[SMART_CSV] {i+1}행 분석: {repr(line[:100])}")
                
                # 통화 서식 패턴 감지 및 복구
                processed_line = self._detect_and_merge_currency_format(line)
                print(f"[SMART_CSV] {i+1}행 처리 후: {repr(processed_line)}")
                
                # 처리된 라인을 쉼표로 분할 (이제 실제 구분자만 남음)
                cells = [cell.strip() for cell in processed_line.split(',')]
                processed_rows.append(cells)
                max_cols = max(max_cols, len(cells))
                
                # 처음 몇 개 셀 로깅 - 인코딩 안전 처리
                for j, cell in enumerate(cells[:3]):
                    safe_cell = safe_repr(cell)
                    safe_print(f"[SMART_CSV] {i+1}행 {j+1}열: {safe_cell}")
            
            # 모든 행의 열 수를 동일하게 맞추기
            for row in processed_rows:
                while len(row) < max_cols:
                    row.append("")
            
            # 헤더와 데이터 분리
            if len(processed_rows) == 1:
                # 단일 행인 경우
                self.headers = [f"열{i+1}" for i in range(len(processed_rows[0]))]
                self.rows = [processed_rows[0]]
            else:
                # 다중 행인 경우 - 모든 행을 데이터로 처리
                self.headers = [f"열{i+1}" for i in range(max_cols)]
                self.rows = processed_rows
            
            self.current_data = self.rows
            print(f"[SMART_CSV] 파싱 완료: {len(self.rows)}행 x {len(self.headers)}열")
            
            return True
            
        except Exception as e:
            print(f"스마트 CSV 데이터 파싱 오류: {e}")
            return False
    
    def _detect_and_merge_currency_format(self, line: str) -> str:
        """통화 서식 쉼표를 감지하고 복구"""
        import re
        
        print(f"[CURRENCY_DETECT] 원본 라인: {repr(line)}")
        
        # 다양한 통화/숫자 서식 패턴들
        patterns = [
            r'\d{1,3}(?:,\d{3})+',  # 천 단위 구분자: 123,456 또는 1,234,567
            r'\d+,\d{1,3}(?!\d)',   # 소수점 스타일: 887,092 (3자리 이하 끝)
        ]
        
        processed = line
        replacements = []  # 변경 사항 추적
        
        for i, pattern in enumerate(patterns):
            matches = list(re.finditer(pattern, processed))
            print(f"[CURRENCY_DETECT] 패턴 {i+1} ({pattern}): {len(matches)}개 매치")
            
            for match in matches:
                original = match.group()
                # 쉼표를 특수 구분자로 임시 대체
                replacement = original.replace(',', '§§§')
                processed = processed.replace(original, replacement, 1)  # 한 번만 교체
                replacements.append(f"{original} → {replacement}")
                print(f"[CURRENCY_DETECT] 교체: {original} → {replacement}")
        
        # 임시 구분자를 다시 쉼표로 복구
        final_processed = processed.replace('§§§', ',')
        
        print(f"[CURRENCY_DETECT] 최종 결과: {repr(final_processed)}")
        print(f"[CURRENCY_DETECT] 총 {len(replacements)}개 교체됨")
        
        return final_processed
    
    def _parse_excel_values_only(self, text: str) -> bool:
        """Excel 값만 추출 파싱 - 각 줄을 하나의 값으로 처리"""
        try:
            print(f"[VALUES_ONLY] Excel 값만 추출 파싱 시작")
            
            lines = text.strip().split('\n')
            if not lines:
                return False
            
            print(f"[VALUES_ONLY] 총 행 수: {len(lines)}")
            
            # 각 줄을 하나의 값으로 처리 (쉼표 포함해서 통째로)
            processed_rows = []
            
            for i, line in enumerate(lines):
                # 줄 전체를 하나의 값으로 처리
                clean_line = line.strip()
                if clean_line:  # 빈 줄이 아닌 경우만
                    processed_rows.append([clean_line])  # 단일 열로 처리
                    print(f"[VALUES_ONLY] {i+1}행: '{clean_line}' (하나의 값으로 처리)")
            
            # 단일 열 데이터로 설정
            self.headers = ["값"]
            self.rows = processed_rows
            self.current_data = self.rows
            
            print(f"[VALUES_ONLY] 파싱 완료: {len(self.rows)}행 x 1열 (각 행이 완전한 값)")
            
            return True
            
        except Exception as e:
            print(f"Excel 값만 추출 파싱 오류: {e}")
            return False
    
    def _parse_line_separated_data(self, text: str) -> bool:
        """줄바꿈으로 구분된 단순 텍스트 데이터 파싱"""
        try:
            lines = [line.strip() for line in text.strip().split('\n') if line.strip()]
            
            if not lines:
                return False
            
            # 단일 열 데이터로 처리
            self.headers = ["데이터"]
            self.rows = [[line] for line in lines]
            self.current_data = self.rows
            
            return True
            
        except Exception as e:
            print(f"라인 구분 데이터 파싱 오류: {e}")
            return False
    
    def _has_header_row(self, first_row: List[str]) -> bool:
        """
        첫 번째 행이 헤더인지 판단
        
        Args:
            first_row: 첫 번째 행 데이터
            
        Returns:
            bool: 헤더 행 여부
        """
        # 숫자만 있으면 헤더가 아님
        numeric_count = 0
        for cell in first_row:
            if cell.strip():
                try:
                    float(cell.strip())
                    numeric_count += 1
                except ValueError:
                    pass
        
        # 50% 이상이 숫자면 헤더가 아님
        return numeric_count < len(first_row) * 0.5
    
    def clear_clipboard(self) -> bool:
        """
        시스템 클립보드를 비움
        
        Returns:
            bool: 클립보드 비우기 성공 여부
        """
        try:
            pyperclip.copy("")
            return True
        except Exception as e:
            print(f"클립보드 비우기 오류: {e}")
            return False
    
    def get_data_info(self) -> dict:
        """
        현재 데이터 정보 반환
        
        Returns:
            dict: 데이터 정보
        """
        return {
            "has_data": self.current_data is not None,
            "rows": len(self.rows),
            "columns": len(self.headers),
            "headers": self.headers.copy(),
            "data_source": self.data_source,
            "last_update": self.last_update
        }
    
    def get_cell_data(self, row: int, col: int) -> str:
        """
        특정 셀의 데이터 반환
        
        Args:
            row: 행 인덱스
            col: 열 인덱스
            
        Returns:
            str: 셀 데이터
        """
        try:
            if (0 <= row < len(self.rows) and 
                0 <= col < len(self.rows[row])):
                return str(self.rows[row][col])
            return ""
        except Exception:
            return ""
    
    def get_sequential_data(self, direction: str, start_row: int = 0, start_col: int = 0) -> List[str]:
        """
        순차적 붙여넣기를 위한 데이터 순서 반환
        
        Args:
            direction: "horizontal" (가로) 또는 "vertical" (세로)
            start_row: 시작 행 인덱스
            start_col: 시작 열 인덱스
            
        Returns:
            List[str]: 순차적으로 붙여넣을 데이터 리스트
        """
        if not self.current_data:
            return []
        
        sequential_data = []
        
        try:
            if direction == "horizontal":
                # 가로 방향: 행별로 순차 진행
                for row_idx in range(start_row, len(self.rows)):
                    start_col_for_row = start_col if row_idx == start_row else 0
                    for col_idx in range(start_col_for_row, len(self.rows[row_idx])):
                        sequential_data.append(str(self.rows[row_idx][col_idx]))
            
            elif direction == "vertical":
                # 세로 방향: 열별로 순차 진행
                max_cols = max(len(row) for row in self.rows) if self.rows else 0
                for col_idx in range(start_col, max_cols):
                    start_row_for_col = start_row if col_idx == start_col else 0
                    for row_idx in range(start_row_for_col, len(self.rows)):
                        if col_idx < len(self.rows[row_idx]):
                            sequential_data.append(str(self.rows[row_idx][col_idx]))
                        else:
                            sequential_data.append("")
            
            return sequential_data
            
        except Exception as e:
            print(f"순차 데이터 생성 오류: {e}")
            return []
    
    def reverse_vertical(self):
        """
        세로반전: 열(컬럼) 순서를 반전
        첫 번째 열이 마지막으로, 마지막 열이 첫 번째로 이동
        """
        if not self.rows or not self.headers:
            return False
            
        try:
            # 헤더 순서 반전
            self.headers.reverse()
            
            # 각 행의 열 데이터 순서 반전
            for row in self.rows:
                row.reverse()
            
            # current_data 업데이트
            self.current_data = self.rows
            self.data_source = f"{self.data_source}_vertical_reversed"
            self.last_update = datetime.now()
            
            print(f"[DATA_REVERSE] 세로반전 완료: {len(self.headers)}개 열 순서 반전됨")
            return True
            
        except Exception as e:
            print(f"세로반전 처리 오류: {e}")
            return False
    
    def reverse_horizontal(self):
        """
        가로반전: 행(row) 순서를 반전
        첫 번째 행이 마지막으로, 마지막 행이 첫 번째로 이동
        """
        if not self.rows:
            return False
            
        try:
            # 행 순서 반전
            self.rows.reverse()
            
            # current_data 업데이트
            self.current_data = self.rows
            self.data_source = f"{self.data_source}_horizontal_reversed"
            self.last_update = datetime.now()
            
            print(f"[DATA_REVERSE] 가로반전 완료: {len(self.rows)}개 행 순서 반전됨")
            return True

        except Exception as e:
            print(f"가로반전 처리 오류: {e}")
            return False

    def remove_duplicates(self) -> tuple:
        """
        중복된 행을 제거하고 고유값만 남김

        Returns:
            tuple: (성공 여부, 제거된 중복 개수, 남은 고유값 개수)
        """
        if not self.rows:
            print("[REMOVE_DUPLICATES] 데이터가 없습니다.")
            return (False, 0, 0)

        try:
            original_count = len(self.rows)

            # 각 행을 튜플로 변환하여 중복 체크 (리스트는 해시 불가)
            seen = set()
            unique_rows = []

            for row in self.rows:
                # 행을 튜플로 변환 (해시 가능하게)
                row_tuple = tuple(row)

                if row_tuple not in seen:
                    seen.add(row_tuple)
                    unique_rows.append(row)
                else:
                    print(f"[REMOVE_DUPLICATES] 중복 발견: {row[:3] if len(row) > 3 else row}")

            removed_count = original_count - len(unique_rows)

            # 데이터 업데이트
            self.rows = unique_rows
            self.current_data = self.rows
            self.data_source = f"{self.data_source}_duplicates_removed"
            self.last_update = datetime.now()

            print(f"[REMOVE_DUPLICATES] 중복 제거 완료: {removed_count}개 제거됨, {len(unique_rows)}개 고유값 남음")
            return (True, removed_count, len(unique_rows))

        except Exception as e:
            print(f"중복 제거 오류: {e}")
            return (False, 0, 0)

    def delete_multiple_rows(self, indices_text: str) -> bool:
        """
        여러 행을 한번에 삭제

        Args:
            indices_text: 삭제할 행 번호들 (1부터 시작, 쉼표로 구분)

        Returns:
            bool: 삭제 성공 여부
        """
        try:
            if not self.rows:
                print("[DELETE_ROWS] 삭제할 데이터가 없습니다.")
                return False

            # 인덱스 문자열 파싱
            indices = self._parse_indices(indices_text)
            if not indices:
                print("[DELETE_ROWS] 유효한 인덱스가 없습니다.")
                return False

            # 1-based index를 0-based로 변환하고 유효성 검사
            valid_indices = []
            for idx in indices:
                zero_based_idx = idx - 1
                if 0 <= zero_based_idx < len(self.rows):
                    valid_indices.append(zero_based_idx)
                else:
                    print(f"[DELETE_ROWS] 인덱스 {idx}는 범위를 벗어남 (1-{len(self.rows)})")

            if not valid_indices:
                print("[DELETE_ROWS] 유효한 인덱스가 없습니다.")
                return False

            # 내림차순 정렬해서 뒤부터 삭제 (인덱스 변화 방지)
            valid_indices.sort(reverse=True)

            # 행 삭제 실행
            deleted_count = 0
            for idx in valid_indices:
                if idx < len(self.rows):
                    deleted_row = self.rows.pop(idx)
                    deleted_count += 1
                    print(f"[DELETE_ROWS] {idx+1}행 삭제됨: {deleted_row[:3] if len(deleted_row) > 3 else deleted_row}")

            # 데이터 업데이트
            self.current_data = self.rows
            self.data_source = f"{self.data_source}_rows_deleted"
            self.last_update = datetime.now()

            print(f"[DELETE_ROWS] 행 삭제 완료: {deleted_count}개 행 삭제됨, 남은 행: {len(self.rows)}개")
            return True

        except Exception as e:
            print(f"행 삭제 오류: {e}")
            return False

    def delete_multiple_cols(self, indices_text: str) -> bool:
        """
        여러 열을 한번에 삭제

        Args:
            indices_text: 삭제할 열 번호들 (1부터 시작, 쉼표로 구분)

        Returns:
            bool: 삭제 성공 여부
        """
        try:
            if not self.rows or not self.headers:
                print("[DELETE_COLS] 삭제할 데이터가 없습니다.")
                return False

            # 인덱스 문자열 파싱
            indices = self._parse_indices(indices_text)
            if not indices:
                print("[DELETE_COLS] 유효한 인덱스가 없습니다.")
                return False

            # 1-based index를 0-based로 변환하고 유효성 검사
            valid_indices = []
            for idx in indices:
                zero_based_idx = idx - 1
                if 0 <= zero_based_idx < len(self.headers):
                    valid_indices.append(zero_based_idx)
                else:
                    print(f"[DELETE_COLS] 인덱스 {idx}는 범위를 벗어남 (1-{len(self.headers)})")

            if not valid_indices:
                print("[DELETE_COLS] 유효한 인덱스가 없습니다.")
                return False

            # 내림차순 정렬해서 뒤부터 삭제 (인덱스 변화 방지)
            valid_indices.sort(reverse=True)

            # 헤더와 각 행의 열 삭제 실행
            deleted_count = 0
            deleted_headers = []

            for idx in valid_indices:
                if idx < len(self.headers):
                    # 헤더 삭제
                    deleted_header = self.headers.pop(idx)
                    deleted_headers.append(deleted_header)

                    # 모든 행에서 해당 열 삭제
                    for row in self.rows:
                        if idx < len(row):
                            row.pop(idx)

                    deleted_count += 1

            # 데이터 업데이트
            self.current_data = self.rows
            self.data_source = f"{self.data_source}_cols_deleted"
            self.last_update = datetime.now()

            print(f"[DELETE_COLS] 열 삭제 완료: {deleted_count}개 열 삭제됨 ({deleted_headers}), 남은 열: {len(self.headers)}개")
            return True

        except Exception as e:
            print(f"열 삭제 오류: {e}")
            return False

    def _parse_indices(self, indices_text: str) -> list:
        """
        인덱스 텍스트를 파싱하여 정수 리스트 반환

        Args:
            indices_text: "1,3,5" 형태의 문자열

        Returns:
            list: 정수 인덱스 리스트
        """
        try:
            indices = []
            if not indices_text.strip():
                return indices

            # 쉼표로 분할하고 공백 제거
            parts = [part.strip() for part in indices_text.split(',')]

            for part in parts:
                if part:  # 빈 문자열이 아닌 경우
                    try:
                        idx = int(part)
                        if idx > 0:  # 1부터 시작하는 인덱스
                            indices.append(idx)
                        else:
                            print(f"[PARSE_INDICES] 무효한 인덱스: {part} (1보다 큰 수여야 함)")
                    except ValueError:
                        print(f"[PARSE_INDICES] 숫자가 아닌 값: {part}")

            # 중복 제거
            indices = list(set(indices))
            return indices

        except Exception as e:
            print(f"인덱스 파싱 오류: {e}")
            return []

    def reset_data(self):
        """데이터 초기화"""
        self.current_data = None
        self.headers = []
        self.rows = []
        self.data_source = ""
        self.last_update = None


if __name__ == "__main__":
    # 테스트 코드
    manager = ClipboardManager()
    
    print("클립보드 데이터 가져오기 테스트...")
    if manager.get_clipboard_data():
        info = manager.get_data_info()
        print(f"데이터 정보: {info}")
        
        # 가로 방향 순차 데이터
        horizontal_data = manager.get_sequential_data("horizontal")
        print(f"가로 방향 데이터: {horizontal_data[:5]}...")  # 처음 5개만 출력
        
        # 세로 방향 순차 데이터
        vertical_data = manager.get_sequential_data("vertical")
        print(f"세로 방향 데이터: {vertical_data[:5]}...")  # 처음 5개만 출력
    else:
        print("클립보드에 데이터가 없습니다.")