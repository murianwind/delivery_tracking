"""택배사 응답 예시(테스트용). 실제 응답에서 정규식·키가 보는 부분만 남긴 형태다."""

HANJIN_HTML = """
<p class="cal-sec"><span class="date">{date}</span> <span class="time">15:30</span></p>
<div class="state"><strong>배송완료</strong></div>
<table><tr>
<td data-label="상품명">운동화</td>
<td data-label="보내는 분">쇼핑몰</td>
<td data-label="받는 분">홍길동</td>
</tr></table>
<table>
<tr><td class="w-org">서울터미널</td>
<td><span class="stateDesc">상품을 접수하였습니다.</span></td></tr>
<tr><td class="w-org">부산대리점</td>
<td><span class="stateDesc">고객님께 물품을 <strong>전달</strong> 하였습니다.</span></td></tr>
</table>
"""

EPOST_HTML = """
<table><tbody>
<tr>
<th>1234</th>
<td>쇼핑몰</td>
<td>홍길동</td>
<td>소포</td>
<td>배달완료</td>
</tr>
</tbody></table>
<table>
<tr>
<td>2026.12.19</td>
<td>09:00</td>
<td><a href="#">서울우편집중국</a></td>
<td>
<span class="evtnm">발송</span>
</td>
</tr>
<tr>
<td>2026.12.20</td>
<td>15:30</td>
<td><a href="#">부산우체국</a></td>
<td>
<span class="evtnm">배달완료</span>
</td>
</tr>
</table>
"""

LOTTE_HTML = """
<table>
<tr>
<th scope="row">발송지</th>
<td>서울</td>
</tr>
<tr>
<th scope="row">도착지</th>
<td>부산</td>
</tr>
<tr>
<th scope="row">배달결과</th>
<td>배달완료</td>
</tr>
</table>
<table>
<tr>
<td>배달 완료</td>
<td>
2026-12-20&nbsp;15:30
</td>
<td>
부산지점
</td>
<td class="left01">고객님께 전달</td>
</tr>
<tr>
<td>상품 이동중</td>
<td>
2026-12-19&nbsp;09:00
</td>
<td>
서울터미널
</td>
<td class="left01">이동</td>
</tr>
</table>
"""

LOGEN_HTML = """
<table>
<tr>
<th>보내시는 분</th>
<td>쇼핑몰</td>
</tr>
<tr>
<th>받으시는 분</th>
<td>홍길동</td>
</tr>
<tr>
<th>상품명</th>
<td>의류</td>
</tr>
<tr>
<th>최종처리시간</th>
<td>2026.12.20 15:30 배송완료</td>
</tr>
</table>
<table><tbody>
<tr>
<td>2026.12.19 09:00</td>
<td>
집하완료
</td>
<td><span>서울</span></td>
</tr>
<tr>
<td>2026.12.20 15:30</td>
<td>
배송완료
</td>
<td><span>기사</span></td>
</tr>
</tbody>
</table>
<table><tr><th>최종처리 사업장</th>
<td>부산지점</td></tr></table>
"""

CJ_SUMMARY = {"data": {"acprNm": "홍*동", "sndrNm": "쇼핑몰", "repGoodsNm": "운동화"}}
CJ_TRACKING = {"data": {"svcOutList": [
    {"workDt": "2026-12-19", "workHms": "09:00:00.0", "crgStDnm": "집화처리", "branNm": "서울"},
    {"workDt": "2026-12-20", "workHms": "15:30:00.0", "crgStDnm": "배송완료", "branNm": "<b>부산</b>"},
]}}
CJ_EMPTY = {"data": None}

KYUNGDONG = {
    "info": {"branch_start": "서울", "branch_end": "부산", "prod": "의류", "pd_dt": "2026-12-19 10:00:00.0"},
    "items": [
        {"reg_date": "2026-12-19 10:00:00.0", "stat": "접수완료", "location": "서울"},
        {"reg_date": "2026-12-20 15:30:00.0", "stat": "배송완료", "location": "부산"},
    ],
}
KYUNGDONG_EMPTY = {"info": {"branch_start": "", "branch_end": "", "prod": "", "pd_dt": ""}, "items": []}
