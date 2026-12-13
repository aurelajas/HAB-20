import csv, openpyxl
from openpyxl.styles import PatternFill, Alignment, Font
W="/home/claude/work"
wb=openpyxl.Workbook(); fill=PatternFill("solid",fgColor="F3F3F3")
ws=wb.active; ws.title="Apartments"
rows=list(csv.reader(open(W+"/apartments.csv")))
ws.append(["Code (provisional)","Block","Floor","Type","Rooms","Area m²","Note","PDF page"])
for r in rows[1:]:
    ws.append([r[0],int(r[1]),int(r[2]),r[3],(float(r[4]) if r[4] else None),float(r[5]),r[6] or None,int(r[7])])
for c in ws[1]: c.fill=fill
n=ws.max_row
for i in range(2,n+1):
    ws.cell(i,6).number_format="0.00"; ws.cell(i,7).alignment=Alignment(wrap_text=True,vertical="top")
for col,wd in zip("ABCDEFGH",[18,8,8,12,8,10,46,10]): ws.column_dimensions[col].width=wd
s=wb.create_sheet("Shops")
sh=list(csv.reader(open(W+"/shops.csv")))
s.append(["Level","Shop no.","Area m²"])
for r in sh[1:]: s.append([r[0],int(r[1]),float(r[2])])
for c in s[1]: c.fill=fill
for i in range(2,s.max_row+1): s.cell(i,3).number_format="0.00"
for col,wd in zip("ABC",[24,10,10]): s.column_dimensions[col].width=wd
m=s.max_row
t=wb.create_sheet("Summary")
t["A1"]="Homes by block"; t["A1"].font=Font(bold=True)
t.append(["Block","Homes","Total area m²"])
for b in range(1,9): t.append([b,f"=COUNTIF(Apartments!B2:B{n},A{b+2})",f"=SUMIF(Apartments!B2:B{n},A{b+2},Apartments!F2:F{n})"])
t.append(["Total","=SUM(B3:B10)","=SUM(C3:C10)"])
t.append([])
t["A13"]="Shops by level"; t["A13"].font=Font(bold=True)
t["A14"],t["B14"],t["C14"]="Level","Shops","Total area m²"
lv=[]; 
for r in sh[1:]:
    if r[0] not in lv: lv.append(r[0])
for i,l in enumerate(lv):
    t.cell(15+i,1,l); t.cell(15+i,2,f"=COUNTIF(Shops!A2:A{m},A{15+i})"); t.cell(15+i,3,f"=SUMIF(Shops!A2:A{m},A{15+i},Shops!C2:C{m})")
e=15+len(lv); t.cell(e,1,"Total"); t.cell(e,2,f"=SUM(B15:B{e-1})"); t.cell(e,3,f"=SUM(C15:C{e-1})")
for r in (2,14):
    for c in t[r][:3]: c.fill=fill
for r in list(range(3,12))+list(range(15,e+1)): t.cell(r,3).number_format="#,##0.00"
for col,wd in zip("ABC",[24,10,16]): t.column_dimensions[col].width=wd
wb.save("/home/claude/work/HAB20-unit-list.xlsx"); print("rows",n-1,"shops",m-1,"levels",lv)
