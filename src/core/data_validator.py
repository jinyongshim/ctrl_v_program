"""
CTRL_V_Viva - 데이터 유효성 검사기
클립보드에서 가져온 데이터의 유효성을 검사하고 정리하는 모듈
"""

import re
from typing import List, Tuple, Dict, Any


class DataValidator:
    """데이터 유효성 검사 및 정리 클래스"""
    
    def __init__(self):
        self.validation_rules = {
            "min_rows": 1,
            "max_rows": 1000,
            "min_cols": 1,
            "max_cols": 50,
            "max_cell_length": 5000,  # 1000 → 5000으로 증가
            "allowed_empty_ratio": 0.9  # 80% → 90%로 증가
        }
    
    def validate_clipboard_data(self, text: str) -> Tuple[bool, str, Dict[str, Any]]:
        """
        클립보드 텍스트 데이터의 유효성 검사
        
        Args:
            text: 클립보드에서 가져온 텍스트
            
        Returns:
            Tuple[bool, str, Dict]: (유효성, 오류메시지, 분석정보)
        """
        if not text or not text.strip():
            return False, "클립보드에 데이터가 없습니다.", {}
        
        # 기본 텍스트 분석
        analysis = self._analyze_text_structure(text)
        
        # 데이터 크기 검사
        size_valid, size_msg = self._validate_data_size(analysis)
        if not size_valid:
            return False, size_msg, analysis
        
        # 데이터 형식 검사
        format_valid, format_msg = self._validate_data_format(text, analysis)
        if not format_valid:
            return False, format_msg, analysis
        
        # 내용 유효성 검사
        content_valid, content_msg = self._validate_content(text, analysis)
        if not content_valid:
            return False, content_msg, analysis
        
        return True, "데이터가 유효합니다.", analysis
    
    def _analyze_text_structure(self, text: str) -> Dict[str, Any]:
        """
        텍스트 구조 분석
        
        Args:
            text: 분석할 텍스트
            
        Returns:
            Dict: 분석 결과
        """
        lines = text.strip().split('\n')
        
        # 구분자 분석
        tab_count = text.count('\t')
        comma_count = text.count(',')
        semicolon_count = text.count(';')
        
        delimiter_info = {
            'tab': tab_count,
            'comma': comma_count,
            'semicolon': semicolon_count
        }
        
        print(f"[VALIDATION] 구분자 분석 - 탭: {tab_count}, 쉼표: {comma_count}, 세미콜론: {semicolon_count}")
        
        # Excel에서 복사한 데이터는 탭이 우선순위 (통화 서식 쉼표와 구분)
        # 탭이 하나라도 있으면 탭을 주 구분자로 인식
        if tab_count > 0:
            primary_delimiter = 'tab'
            print(f"[VALIDATION] 탭 구분자로 인식 (Excel 데이터)")
        elif comma_count > semicolon_count:
            primary_delimiter = 'comma'
            print(f"[VALIDATION] 쉼표 구분자로 인식 (CSV 데이터)")
        elif semicolon_count > 0:
            primary_delimiter = 'semicolon'
            print(f"[VALIDATION] 세미콜론 구분자로 인식")
        else:
            primary_delimiter = 'tab'  # 기본값
            print(f"[VALIDATION] 기본 탭 구분자로 설정")
        
        # 각 줄의 셀 수 분석
        cell_counts = []
        if primary_delimiter == 'tab':
            cell_counts = [len(line.split('\t')) for line in lines]
        elif primary_delimiter == 'comma':
            cell_counts = [len(line.split(',')) for line in lines]
        else:
            cell_counts = [1 for _ in lines]  # 단일 열로 처리
        
        # 빈 셀 비율 계산
        total_cells = sum(cell_counts) if cell_counts else 0
        empty_cells = 0
        
        for line in lines:
            if primary_delimiter == 'tab':
                cells = line.split('\t')
            elif primary_delimiter == 'comma':
                cells = line.split(',')
            else:
                cells = [line]
            
            empty_cells += sum(1 for cell in cells if not cell.strip())
        
        empty_ratio = empty_cells / total_cells if total_cells > 0 else 0
        
        return {
            'total_lines': len(lines),
            'max_cells_per_line': max(cell_counts) if cell_counts else 0,
            'min_cells_per_line': min(cell_counts) if cell_counts else 0,
            'avg_cells_per_line': sum(cell_counts) / len(cell_counts) if cell_counts else 0,
            'primary_delimiter': primary_delimiter,
            'delimiter_counts': delimiter_info,
            'empty_ratio': empty_ratio,
            'total_cells': total_cells,
            'consistent_columns': len(set(cell_counts)) == 1,  # 모든 행이 같은 열 수인지
            'estimated_data_type': self._estimate_data_type(lines, primary_delimiter)
        }
    
    def _estimate_data_type(self, lines: List[str], delimiter: str) -> str:
        """
        데이터 타입 추정
        
        Args:
            lines: 텍스트 라인들
            delimiter: 구분자 타입
            
        Returns:
            str: 추정된 데이터 타입
        """
        if not lines:
            return "empty"
        
        # 샘플 데이터로 타입 추정
        sample_size = min(5, len(lines))
        sample_lines = lines[:sample_size]
        
        numeric_count = 0
        date_count = 0
        text_count = 0
        
        for line in sample_lines:
            if delimiter == 'tab':
                cells = line.split('\t')
            elif delimiter == 'comma':
                cells = line.split(',')
            else:
                cells = [line]
            
            for cell in cells[:3]:  # 처음 3개 셀만 확인
                cell = cell.strip()
                if not cell:
                    continue
                
                if self._is_number(cell):
                    numeric_count += 1
                elif self._is_date(cell):
                    date_count += 1
                else:
                    text_count += 1
        
        # 가장 많은 타입으로 결정
        if numeric_count > text_count and numeric_count > date_count:
            return "numeric"
        elif date_count > 0:
            return "mixed_with_dates"
        else:
            return "text"
    
    def _is_number(self, text: str) -> bool:
        """숫자인지 확인"""
        try:
            float(text.replace(',', ''))  # 쉼표 제거 후 숫자 변환 시도
            return True
        except ValueError:
            return False
    
    def _is_date(self, text: str) -> bool:
        """날짜인지 확인"""
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\d{4}/\d{2}/\d{2}',  # YYYY/MM/DD
            r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
        ]
        
        for pattern in date_patterns:
            if re.match(pattern, text.strip()):
                return True
        return False
    
    def _validate_data_size(self, analysis: Dict[str, Any]) -> Tuple[bool, str]:
        """
        데이터 크기 유효성 검사
        
        Args:
            analysis: 텍스트 분석 결과
            
        Returns:
            Tuple[bool, str]: (유효성, 오류메시지)
        """
        rows = analysis['total_lines']
        cols = analysis['max_cells_per_line']
        
        if rows < self.validation_rules['min_rows']:
            return False, f"최소 {self.validation_rules['min_rows']}행 이상의 데이터가 필요합니다."
        
        if rows > self.validation_rules['max_rows']:
            return False, f"최대 {self.validation_rules['max_rows']}행까지만 처리 가능합니다. (현재: {rows}행)"
        
        if cols < self.validation_rules['min_cols']:
            return False, f"최소 {self.validation_rules['min_cols']}열 이상의 데이터가 필요합니다."
        
        if cols > self.validation_rules['max_cols']:
            return False, f"최대 {self.validation_rules['max_cols']}열까지만 처리 가능합니다. (현재: {cols}열)"
        
        return True, ""
    
    def _validate_data_format(self, text: str, analysis: Dict[str, Any]) -> Tuple[bool, str]:
        """
        데이터 형식 유효성 검사
        
        Args:
            text: 원본 텍스트
            analysis: 텍스트 분석 결과
            
        Returns:
            Tuple[bool, str]: (유효성, 오류메시지)
        """
        # 일관성 있는 열 구조 확인 (더욱 완화된 검사)
        if not analysis['consistent_columns'] and analysis['total_lines'] > 1:
            # 단일 행이 아닌 경우에만 열 일관성 확인
            col_diff = analysis['max_cells_per_line'] - analysis['min_cells_per_line']
            if col_diff > 20:  # 20열 이상 차이나면 경고 (5열 → 20열로 더욱 완화)
                return False, f"데이터의 열 구조가 매우 일관적이지 않습니다. (최대: {analysis['max_cells_per_line']}열, 최소: {analysis['min_cells_per_line']}열)"
        
        # 너무 긴 셀 데이터 확인
        lines = text.strip().split('\n')
        delimiter_map = {'tab': '\t', 'comma': ',', 'semicolon': ';'}
        delimiter = delimiter_map.get(analysis['primary_delimiter'], '\t')
        
        print(f"[VALIDATION] 셀 길이 검사 시작, 최대 허용 길이: {self.validation_rules['max_cell_length']}자")
        
        for i, line in enumerate(lines):
            cells = line.split(delimiter)
            for j, cell in enumerate(cells):
                cell_length = len(cell.strip())
                if cell_length > 0:  # 빈 셀이 아닌 경우만 로그 출력
                    try:
                        # 유니코드 인코딩 오류 방지 (로깅용으로만 안전하게 처리)
                        safe_cell = repr(cell[:50])  # repr()를 사용해서 안전하게 출력
                        print(f"[VALIDATION] {i+1}행 {j+1}열: {safe_cell}... (길이: {cell_length}자)")
                    except Exception as e:
                        print(f"[VALIDATION] {i+1}행 {j+1}열: <인코딩 오류> (길이: {cell_length}자)")
                
                if cell_length > self.validation_rules['max_cell_length']:
                    return False, f"{i+1}행 {j+1}열의 데이터가 너무 깁니다. (현재: {cell_length}자, 최대: {self.validation_rules['max_cell_length']}자)"
        
        return True, ""
    
    def _validate_content(self, text: str, analysis: Dict[str, Any]) -> Tuple[bool, str]:
        """
        데이터 내용 유효성 검사
        
        Args:
            text: 원본 텍스트
            analysis: 텍스트 분석 결과
            
        Returns:
            Tuple[bool, str]: (유효성, 오류메시지)
        """
        # 빈 데이터 비율 확인
        if analysis['empty_ratio'] > self.validation_rules['allowed_empty_ratio']:
            return False, f"빈 셀이 너무 많습니다. ({analysis['empty_ratio']*100:.1f}% > {self.validation_rules['allowed_empty_ratio']*100}%)"
        
        # 특수 문자 확인 (제어 문자 등)
        control_chars = sum(1 for c in text if ord(c) < 32 and c not in '\t\n\r')
        if control_chars > 0:
            return False, "데이터에 처리할 수 없는 특수 문자가 포함되어 있습니다."
        
        return True, ""
    
    def clean_data(self, text: str) -> str:
        """
        데이터 정리 및 정규화
        
        Args:
            text: 정리할 텍스트
            
        Returns:
            str: 정리된 텍스트
        """
        # 줄바꿈 정규화
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # 특수 공백 문자 정규화 (논브레이킹 스페이스 등)
        text = text.replace('\xa0', ' ')  # 논브레이킹 스페이스 → 일반 스페이스
        text = text.replace('\u2000', ' ')  # En Quad
        text = text.replace('\u2001', ' ')  # Em Quad
        text = text.replace('\u2002', ' ')  # En Space
        text = text.replace('\u2003', ' ')  # Em Space
        text = text.replace('\u2004', ' ')  # Three-Per-Em Space
        text = text.replace('\u2005', ' ')  # Four-Per-Em Space
        text = text.replace('\u2006', ' ')  # Six-Per-Em Space
        text = text.replace('\u2007', ' ')  # Figure Space
        text = text.replace('\u2008', ' ')  # Punctuation Space
        text = text.replace('\u2009', ' ')  # Thin Space
        text = text.replace('\u200A', ' ')  # Hair Space
        
        # 각 줄의 앞뒤 공백 제거
        lines = []
        for line in text.split('\n'):
            # 빈 줄 제거
            if line.strip():
                lines.append(line.rstrip())
        
        return '\n'.join(lines)
    
    def get_validation_summary(self, analysis: Dict[str, Any]) -> str:
        """
        유효성 검사 결과 요약
        
        Args:
            analysis: 분석 결과
            
        Returns:
            str: 요약 메시지
        """
        summary = []
        summary.append(f"📊 데이터 구조: {analysis['total_lines']}행 x {analysis['max_cells_per_line']}열")
        summary.append(f"🔧 구분자: {analysis['primary_delimiter']}")
        summary.append(f"📋 데이터 타입: {analysis['estimated_data_type']}")
        summary.append(f"📈 빈 셀 비율: {analysis['empty_ratio']*100:.1f}%")
        
        if analysis['consistent_columns']:
            summary.append("✅ 열 구조 일관성: 양호")
        else:
            summary.append("⚠️ 열 구조 일관성: 주의 필요")
        
        return '\n'.join(summary)


if __name__ == "__main__":
    validator = DataValidator()
    test_data = "이름\t나이\t직업\n홍길동\t25\t개발자\n김철수\t30\t디자이너"
    is_valid, message, analysis = validator.validate_clipboard_data(test_data)
    print(f"유효성: {is_valid}, 메시지: {message}")
    print(validator.get_validation_summary(analysis))