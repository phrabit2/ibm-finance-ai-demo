"""
Revenue Estimation Excel Generator
JSON 데이터를 읽어서 Revenue Estimation Excel 파일을 생성하는 스크립트
"""

import json
from datetime import datetime
from dateutil.relativedelta import relativedelta
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import calendar


def load_json_data(json_file_path):
    """JSON 파일을 읽어서 데이터 반환"""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def parse_date(date_str):
    """날짜 문자열을 datetime 객체로 변환"""
    return datetime.strptime(date_str, '%Y-%m-%d')


def get_last_day_of_month(year, month):
    """해당 월의 마지막 날짜 반환"""
    last_day = calendar.monthrange(year, month)[1]
    return datetime(year, month, last_day)


def format_project_type(project_type_data):
    """프로젝트 타입 데이터를 문자열로 포맷"""
    category = project_type_data.get('category', '')
    
    # 정확한 매칭을 위해 소문자로 변환하여 비교
    category_lower = category.lower()
    
    # 각 프로젝트 유형별로 정확히 매칭
    if 'managed services' in category_lower:
        return 'Managed Services'
    elif 'fixed payment schedule' in category_lower:
        return 'Fixed Payment Schedule'
    elif 'milestone' in category_lower:
        return 'Milestone'
    elif 'implementation' in category_lower:
        return 'Implementation'
    elif 'advisory' in category_lower:
        return 'Advisory'
    elif 't&m' in category_lower or 'time and materials' in category_lower:
        return 'T&M'
    elif 'other' in category_lower:
        return 'Other'
    else:
        # 기본값: 원본 category 반환
        return category if category else 'Other'


def create_project_summary(project_summary_data):
    """프로젝트 요약 생성"""
    description = project_summary_data.get('description', '')
    components = project_summary_data.get('main_components', [])
    
    summary = description
    if components:
        summary += ". " + ", ".join(components)
    
    return summary


def generate_month_range(start_date, end_date, bill_in_arrears):
    """프로젝트 기간의 월별 날짜 리스트 생성"""
    months = []
    current = start_date.replace(day=1)
    end = end_date.replace(day=1)
    
    while current <= end:
        # 해당 월의 마지막 날짜
        last_day = get_last_day_of_month(current.year, current.month)
        months.append(last_day)
        current += relativedelta(months=1)
    
    # 익월청구인 경우 마지막 월 다음 달 추가
    if bill_in_arrears:
        next_month = end + relativedelta(months=1)
        last_day = get_last_day_of_month(next_month.year, next_month.month)
        months.append(last_day)
    
    return months


def create_payment_dict(payment_schedule):
    """지급 일정을 딕셔너리로 변환 (YYYY-MM 형식을 키로 사용)"""
    payment_dict = {}
    for payment in payment_schedule:
        date_key = payment['date']  # "2026-02" 형식
        payment_dict[date_key] = payment['amount']
    return payment_dict


def fill_fact_sheet(ws, data):
    """Fact_Sheet 시트 채우기"""
    contract_info = data['contract_info']
    project_summary = data['project_summary']
    
    # C4: 계약명
    ws['C4'] = contract_info['contract_name']
    
    # C5: 계약금액
    ws['C5'] = contract_info['contract_amount']['value']
    
    # C6: 프로젝트사인일
    sign_date = parse_date(contract_info['project_sign_date'])
    ws['C6'] = sign_date
    ws['C6'].number_format = 'YYYY-MM-DD'
    
    # C7: 프로젝트시작일
    start_date = parse_date(contract_info['project_start_date'])
    ws['C7'] = start_date
    ws['C7'].number_format = 'YYYY-MM-DD'
    
    # C8: 기간월수
    ws['C8'] = contract_info['duration_months']
    
    # C9: 프로젝트 종료일 (계산용)
    end_date = parse_date(contract_info['project_end_date'])
    ws['C9'] = end_date
    ws['C9'].number_format = 'YYYY-MM-DD'
    
    # C10: 프로젝트 유형
    ws['C10'] = format_project_type(contract_info['project_type'])
    
    # C11: 익월청구여부
    bill_in_arrears = contract_info['billing_cycle']['next_month_billing']
    ws['C11'] = 'Yes' if bill_in_arrears else 'No'
    
    # C12: 프로젝트 요약
    ws['C12'] = create_project_summary(project_summary)
    
    # C13: 월별 Billing 금액(평균) - 수식 유지
    if ws['C13'].value and isinstance(ws['C13'].value, str) and ws['C13'].value.startswith('='):
        pass  # 수식이 이미 있으면 유지
    else:
        ws['C13'] = f'=IF(AND(C5<>"",C8<>"",C8<>0),C5/C8,"")'

    # E10: 프로젝트 유형의 근거 - US GAAP 기준 추출
    us_gaap_criteria = contract_info.get('project_type', {}).get('us_gaap_criteria', '')
    ws['E10'] = us_gaap_criteria
    print(f"US GAAP 기준: {us_gaap_criteria}")  # 디버깅 출력 추가

    # C15: 최근 기준환율 (종가) 입력
    # JSON 파일에서 exchange_rate 정보 읽기
    exchange_rate_data = data.get('exchange_rate', {}).get('USD_to_KRW', {})
    exchange_rate = exchange_rate_data.get('rate', '')
    ws['C15'] = exchange_rate
    print(f"환율: {exchange_rate}")  # 디버깅 출력 추가

    # E15: 환율 근거 입력
    # base_date와 source를 조합하여 입력
    base_date = exchange_rate_data.get('base_date', '')
    source = exchange_rate_data.get('source', '')
    if base_date and source:
        exchange_rate_source = f"기준일 (종가) : {base_date}, 소스 : {source}"
    else:
        exchange_rate_source = ''
    ws['E15'] = exchange_rate_source
    print(f"환율 근거: {exchange_rate_source}")  # 디버깅 출력 추가


def fill_billing_case(ws, data):
    """Billing_Case 시트 채우기"""
    contract_info = data['contract_info']
    payment_schedule = data['payment_schedule']
    
    # 날짜 파싱
    start_date = parse_date(contract_info['project_start_date'])
    end_date = parse_date(contract_info['project_end_date'])
    bill_in_arrears = contract_info['billing_cycle']['next_month_billing']
    
    # P2 셀에 익월청구여부 설정
    ws['P2'] = 'Yes' if bill_in_arrears else 'No'
    
    # 월별 날짜 생성
    month_dates = generate_month_range(start_date, end_date, bill_in_arrears)
    
    # 지급 일정 딕셔너리 생성
    payment_dict = create_payment_dict(payment_schedule)
    
    # 4행부터 데이터 입력 시작
    start_row = 4
    
    for idx, month_end in enumerate(month_dates):
        row = start_row + idx
        
        # A열: Month End (월의 마지막 날)
        ws[f'A{row}'] = month_end
        ws[f'A{row}'].number_format = 'YYYY-MM-DD'
        
        # B열: Billing amount
        month_key = month_end.strftime('%Y-%m')
        
        # 익월청구인 경우 이전 달의 청구금액을 현재 달에 기입
        if bill_in_arrears:
            if idx > 0:
                prev_month = month_dates[idx - 1]
                prev_month_key = prev_month.strftime('%Y-%m')
                billing_amount = payment_dict.get(prev_month_key, None)
            else:
                # 첫 달(idx == 0)인 경우 billing_amount는 0
                billing_amount = None
        else:
            billing_amount = payment_dict.get(month_key, None)
        
        if billing_amount:
            ws[f'B{row}'] = billing_amount
        else:
            ws[f'B{row}'] = ''
        
        # C열: Month (YYYY-MM 형식) - TEXT 함수 사용
        ws[f'C{row}'] = f'=TEXT(A{row},"yyyy-mm")'
        
        # D열: Month Start (해당 월의 첫날) - EOMONTH 함수 사용
        ws[f'D{row}'] = f'=EOMONTH(A{row},-1)+1'
        ws[f'D{row}'].number_format = 'YYYY-MM-DD'
        
        # E열: Service Days - 수식
        ws[f'E{row}'] = f'=MAX(0,MIN(A{row},Fact_Sheet!$C$9)-MAX(D{row},Fact_Sheet!$C$7)+1)'
        
        # F열: Total Project Days - 수식 (첫 행에만 계산, 나머지는 참조)
        if row == start_row:
            ws[f'F{row}'] = f'=Fact_Sheet!$C$9-Fact_Sheet!$C$7+1'
        else:
            ws[f'F{row}'] = f'=$F${start_row}'
        
        # G열: Monthly Progress - 수식
        ws[f'G{row}'] = f'=E{row}/F{row}'
        
        # H열: Service Amount - 수식
        ws[f'H{row}'] = f'=Fact_Sheet!$C$5*G{row}'
        
        # 마지막 행 여부 확인
        is_last_row = (idx == len(month_dates) - 1)
        
        # I열: Actual Billing This Month - 수식
        # 마지막 행과 그렇지 않은 행을 분리
        if is_last_row:
            # 마지막 행인 경우
            ws[f'I{row}'] = f'=Fact_Sheet!$C$5-SUM($I${start_row}:I{row-1})'
        else:
            # 마지막 행이 아닌 경우
            ws[f'I{row}'] = f'=B{row}'

        # J열: Threshold - 수식
        ws[f'J{row}'] = f'=IF(MONTH(A{row})=12,0,$P$3)'
        
        # K열: Threshold Flag - 수식
        # 마지막 행과 그렇지 않은 행을 분리
        if is_last_row:
            # 마지막 행인 경우
            ws[f'K{row}'] = 'N/A'
        else:
            # 마지막 행이 아닌 경우 (I{row+1}이 빈 셀일 경우 0으로 간주)
            ws[f'K{row}'] = f'=IF(IF(I{row+1}="",0,I{row+1})>=J{row},"At/Above Threshold","Below Threshold")'
        
        # L열: Booked Revenue - 수식
        if row == start_row:
            # 첫 번째 행 (L4)
            if is_last_row:
                # 마지막 행이면서 첫 행인 경우 (데이터가 1개만 있는 경우)
                ws[f'L{row}'] = f'=Fact_Sheet!$C$5'
            else:
                # 첫 행이지만 마지막 행이 아닌 경우
                ws[f'L{row}'] = f'=IF($P$2="No",I{row},IF(I{row+1}>$P$3,I{row+1},IF(MONTH(A{row})=12,I{row}+I{row+1},IF(MONTH(A{row})=1,0,I{row}))))'
        else:
            # 두 번째 행 이후 (L5, L6, ...)
            if is_last_row:
                # 마지막 행인 경우
                ws[f'L{row}'] = f'=Fact_Sheet!$C$5-SUM($L${start_row}:L{row-1})'
            else:
                # 마지막 행이 아닌 경우
                ws[f'L{row}'] = f'=IF($P$2="No",I{row},IF(I{row+1}>$P$3,I{row+1},IF(MONTH(A{row})=12,I{row}+I{row+1},IF(MONTH(A{row})=1,0,I{row}))))'
        
        # M열: Comment (기존 N열)
        month_num = month_end.month
        if bill_in_arrears:
            if month_num == 1:
                ws[f'M{row}'] = 'Threshold exception: Jan rev 0'
            else:
                ws[f'M{row}'] = 'Arrears scenario'
        else:
            ws[f'M{row}'] = 'No arrears scenario'
            
    # 모든 행 생성후 이후 행부터 100 행까지 행삭제
    last_row = start_row + len(month_dates) - 1
    if last_row < 100:
        ws.delete_rows(last_row + 1, 100 - last_row)


def fill_poc_case(ws, data):
    """POC_Case 시트 채우기"""
    contract_info = data['contract_info']
    payment_schedule = data['payment_schedule']
    
    # 날짜 파싱
    start_date = parse_date(contract_info['project_start_date'])
    end_date = parse_date(contract_info['project_end_date'])
    bill_in_arrears = contract_info['billing_cycle']['next_month_billing']
    
    # 월별 날짜 생성
    month_dates = generate_month_range(start_date, end_date, bill_in_arrears)
    
    # 지급 일정 딕셔너리 생성
    payment_dict = create_payment_dict(payment_schedule)
    
    # 4행부터 데이터 입력 시작
    start_row = 4
    
    for idx, month_end in enumerate(month_dates):
        row = start_row + idx
        
        # A열: Month End (월의 마지막 날)
        ws[f'A{row}'] = month_end
        ws[f'A{row}'].number_format = 'YYYY-MM-DD'
        
        # B열: Billing amount
        month_key = month_end.strftime('%Y-%m')
        
        # 익월청구인 경우 이전 달의 청구금액을 현재 달에 기입
        if bill_in_arrears and idx > 0:
            prev_month = month_dates[idx - 1]
            prev_month_key = prev_month.strftime('%Y-%m')
            billing_amount = payment_dict.get(prev_month_key, None)
        else:
            billing_amount = payment_dict.get(month_key, None)
        
        if billing_amount:
            ws[f'B{row}'] = billing_amount
        else:
            ws[f'B{row}'] = ''
        
        # C열: Month (YYYY-MM 형식) - TEXT 함수 사용
        ws[f'C{row}'] = f'=TEXT(A{row},"yyyy-mm")'
        
        # D열: Month Start (해당 월의 첫날) - EOMONTH 함수 사용
        ws[f'D{row}'] = f'=EOMONTH(A{row},-1)+1'
        ws[f'D{row}'].number_format = 'YYYY-MM-DD'
        
        # E열: Service Days - 수식
        ws[f'E{row}'] = f'=MAX(0,MIN(A{row},Fact_Sheet!$C$9)-MAX(D{row},Fact_Sheet!$C$7)+1)'
        
        # F열: Total Project Days - 수식 (첫 행에만 계산, 나머지는 참조)
        if row == start_row:
            ws[f'F{row}'] = f'=Fact_Sheet!$C$9-Fact_Sheet!$C$7+1'
        else:
            ws[f'F{row}'] = f'=$F${start_row}'
        
        # G열: Monthly Progress - 수식
        ws[f'G{row}'] = f'=E{row}/F{row}'
    
        # H열: Cumulative Billing - 수식
        ws[f'H{row}'] = f'=SUM($G${start_row}:G{row})'
        
        # I열: Avg. monthly billing amount - 수식
        ws[f'I{row}'] = f'=Fact_Sheet!$C$13'
        
        # J열: Service Amount - 수식
        ws[f'J{row}'] = f'=Fact_Sheet!$C$5*E{row}/F{row}'
        
        # K열: Revenue Recognition - 수식
        if idx == 0:
            # 첫 번째 행
            ws[f'K{row}'] = f'=J{row}*0.9'
        else:
            # 두 번째 행 이후
            ws[f'K{row}'] = f'=IF(A{row+1}<>"", J{row}*0.9, Fact_Sheet!$C$5-SUM($K${start_row}:K{row-1}))'
        
        # L열: Cumulative Revenue - 수식
        ws[f'L{row}'] = f'=SUM($K${start_row}:K{row})'
    
    # 모든 행 생성후 이후 행부터 100 행까지 행삭제
    last_row = start_row + len(month_dates) - 1
    if last_row < 100:
        ws.delete_rows(last_row + 1, 100 - last_row)


def fill_key_risks(ws, data):
    """Key_Risks 시트 채우기"""
    key_risks = data.get('contract_risk_checklist', {}).get('key_risks', [])
    
    if not key_risks:
        print("Warning: No key_risks data found in JSON")
        return
    
    # 4행부터 데이터 입력 시작
    start_row = 4
    
    for idx, risk in enumerate(key_risks):
        row = start_row + idx
        
        # A열: Category
        ws[f'A{row}'] = risk.get('category', '')
        
        # B열: Description
        ws[f'B{row}'] = risk.get('description', '')
        
        # C열: Impact
        ws[f'C{row}'] = risk.get('impact', '')
        
        # D열: Probability
        ws[f'D{row}'] = risk.get('probability', '')
        
        # E열: Mitigation
        ws[f'E{row}'] = risk.get('mitigation', '')
    
    print(f"Key_Risks sheet filled with {len(key_risks)} risk items")


def build_workbook(data, template_file_path):
    """
    JSON 데이터(dict)와 템플릿을 받아 채워진 openpyxl Workbook을 반환한다.

    파일 경로에 의존하지 않으므로 CLI(generate_excel)와 웹(excel_builder) 양쪽에서
    동일한 로직을 재사용할 수 있다.

    Args:
        data: 분석 결과 JSON dict
        template_file_path: 템플릿 Excel 파일 경로

    Returns:
        openpyxl.Workbook (저장되지 않은 상태)
    """
    # 템플릿 파일 로드
    print(f"Loading template from: {template_file_path}")
    wb = load_workbook(template_file_path)

    # Fact_Sheet 시트 채우기
    print("Filling Fact_Sheet...")
    if 'Fact_Sheet' in wb.sheetnames:
        ws_fact = wb['Fact_Sheet']
        fill_fact_sheet(ws_fact, data)
    else:
        print("Warning: Fact_Sheet not found in template")

    # POC case 인지 Billing case 인지 확인
    project_type_category = data['contract_info']['project_type']['category'].lower()
    
    # Billing case 판단: Managed Services, Fixed Payment Schedule
    is_billing_case = 'managed services' in project_type_category or 'fixed payment schedule' in project_type_category
    
    # POC case 판단: Milestone, Implementation, Advisory
    is_poc_case = 'milestone' in project_type_category or 'implementation' in project_type_category or 'advisory' in project_type_category
    
    # POC, Billing을 구분할 수 없을 경우 Fact_Sheet 시트만 생성하고 종료
    if not is_poc_case and not is_billing_case:
        print("Warning: Cannot determine case type (POC or Billing). Only Fact_Sheet will be generated.")
        print(f"Project type category: {data['contract_info']['project_type']['category']}")
        print("Excel workbook built with Fact_Sheet only!")
        return wb
    
    # POC case인 경우
    if is_poc_case:
        print("POC Case detected - Filling POC_Case sheet...")
        if 'POC_Case' in wb.sheetnames:
            ws_poc = wb['POC_Case']
            fill_poc_case(ws_poc, data)
        else:
            print("Warning: POC_Case sheet not found in template")
    
    # Billing case인 경우
    if is_billing_case:
        print("Billing Case detected - Filling Billing_Case sheet...")
        if 'Billing_Case' in wb.sheetnames:
            ws_billing = wb['Billing_Case']
            fill_billing_case(ws_billing, data)
        else:
            print("Warning: Billing_Case not found in template")
        
        # Billing case인 경우 POC_Case 시트 삭제
        if 'POC_Case' in wb.sheetnames:
            print("Removing POC_Case sheet for Billing case...")
            wb.remove(wb['POC_Case'])
    
    # POC case인 경우 Billing_Case 시트 삭제
    if is_poc_case:
        if 'Billing_Case' in wb.sheetnames:
            print("Removing Billing_Case sheet for POC case...")
            wb.remove(wb['Billing_Case'])
    
    # Key_Risks 시트 채우기 (POC case 또는 Billing case 완료 후)
    if is_poc_case or is_billing_case:
        print("Filling Key_Risks sheet...")
        if 'Key_Risks' in wb.sheetnames:
            ws_key_risks = wb['Key_Risks']
            fill_key_risks(ws_key_risks, data)
        else:
            print("Warning: Key_Risks sheet not found in template")
    
    # Fact_Sheet 시트에 포커스가 가게 함
    if 'Fact_Sheet' in wb.sheetnames:
        wb.active = wb['Fact_Sheet']

    print("Excel workbook built successfully!")
    return wb


def generate_excel(json_file_path, template_file_path, output_file_path):
    """
    JSON 파일을 읽어서 템플릿 기반으로 Excel 파일을 생성하고 경로에 저장한다. (CLI 호환)

    Args:
        json_file_path: 입력 JSON 파일 경로
        template_file_path: 템플릿 Excel 파일 경로
        output_file_path: 출력 Excel 파일 경로
    """
    print(f"Loading JSON data from: {json_file_path}")
    data = load_json_data(json_file_path)

    wb = build_workbook(data, template_file_path)

    print(f"Saving to: {output_file_path}")
    wb.save(output_file_path)
    print("Excel file generated successfully!")


def main():
    """메인 함수"""
    import sys
    
    # 파일 경로 설정
    # 커맨드 라인 인자로 JSON 파일 경로를 받되, 없으면 기본값 사용
    if len(sys.argv) > 1:
        json_file = sys.argv[1]
    else:
        json_file = 'outputfile/계약결과물.json'
    
    template_file = 'Revenue_Estimation_Result_Template.xlsx'
    
    try:
        # JSON 파일에서 계약명 읽기
        print(f"Using JSON file: {json_file}")
        data = load_json_data(json_file)
        contract_name = data['contract_info']['contract_name']
        
        # 파일명에 사용할 수 없는 문자 및 공백 제거 (Windows/Mac/Linux 호환)
        safe_contract_name = contract_name.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_').replace(' ', '_')
        
        # 출력 파일 경로 생성
        output_file = f'outputfile/Revenue_Estimation_Result_{safe_contract_name}.xlsx'
        
        generate_excel(json_file, template_file, output_file)
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}")
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

# Made with Bob
