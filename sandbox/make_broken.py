"""Generate small IFC test files in sandbox/broken/."""
from pathlib import Path

OUT = Path(__file__).parent / "broken"
OUT.mkdir(exist_ok=True)

HEADER = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [ReferenceView_V1.2]'),'2;1');
FILE_NAME('{name}','2026-10-23T10:00:00',('tester'),('MBI'),'','handwritten','');
{schema}
ENDSEC;
DATA;
"""
SCHEMA = "FILE_SCHEMA(('IFC4'));"
BODY = """#1=IFCPERSON($,'Hu','Hanjin',$,$,$,$,$);
#2=IFCORGANIZATION($,'MBI',$,$,$);
#3=IFCPERSONANDORGANIZATION(#1,#2,$);
#4=IFCAPPLICATION(#2,'1.0','Handwritten','HW');
#5=IFCOWNERHISTORY(#3,#4,$,.NOCHANGE.,$,$,$,0);
#6=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#7=IFCUNITASSIGNMENT((#6));
#8=IFCCARTESIANPOINT((0.,0.,0.));
#9=IFCAXIS2PLACEMENT3D(#8,$,$);
#10=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#9,$);
#11=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',#5,'Test project',$,$,$,$,(#10),#7);
#12=IFCLOCALPLACEMENT($,#9);
#13=IFCSITE('1BJXcvlAH6o7AOctj_Fxdd',#5,'Site',$,$,#12,$,$,.ELEMENT.,$,$,$,$,$);
#14=IFCRELAGGREGATES('2Xy3aHGxnisLq1FJRvXomk',#5,$,$,#11,(#13));
{extra}"""
END = "ENDSEC;\nEND-ISO-10303-21;\n"


def write(name, schema=SCHEMA, extra="", end=END, body=BODY, trunc=None):
    text = HEADER.format(name=name, schema=schema) + body.format(extra=extra) + end
    if trunc:
        text = text[:trunc]
    (OUT / name).write_text(text, encoding="utf-8")


write("ok_minimal.ifc")
# 1 Truncated mid-record: no ENDSEC, no END-ISO
t = HEADER.format(name="truncated.ifc", schema=SCHEMA) + BODY.format(extra="")
(OUT / "truncated.ifc").write_text(t[: t.index("#11=") + 40], encoding="utf-8")
# 2 Bad entity reference: wall placement points to #999, which does not exist
write("bad_reference.ifc", extra=(
    "#20=IFCWALL('3vB2YO$MX4xv5uCqZZG05x',#5,'Wall',$,$,#999,$,$,$);\n"))
# 3a Unknown schema, 3b missing schema header
write("wrong_schema.ifc", schema="FILE_SCHEMA(('IFC9X9'));")
write("missing_schema.ifc", schema="")
# 4 Missing required attribute: IfcWall GlobalId is $
write("missing_required_attr.ifc", extra=(
    "#20=IFCWALL($,#5,'Wall',$,$,#12,$,$,$);\n"))
print(sorted(p.name for p in OUT.iterdir()))
