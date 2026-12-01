"""Generate a Tableau workbook (.twb) with 5 sheets and one dashboard,
using the chart-ready CSVs in outputs/dashboard/.

Open the result in Tableau Public, then File > Save to Tableau Public As...
"""
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "outputs" / "dashboard"
EXTRACT_DIR = ROOT / "tableau" / "extracts"
OUT = ROOT / "tableau" / "UK_Online_Retail_Dashboard.twb"

# name -> list of (column, tableau datatype, role, type)
SOURCES = {
    "kpis": [("revenue", "real", "measure", "quantitative"),
             ("orders", "integer", "measure", "quantitative"),
             ("customers", "integer", "measure", "quantitative"),
             ("avg_order_value", "real", "measure", "quantitative")],
    "monthly": [("month", "date", "dimension", "ordinal"),
                ("revenue", "real", "measure", "quantitative"),
                ("orders", "integer", "measure", "quantitative")],
    "products": [("product", "string", "dimension", "nominal"),
                 ("revenue", "real", "measure", "quantitative")],
    "countries": [("country", "string", "dimension", "nominal"),
                  ("revenue", "real", "measure", "quantitative")],
    "segments": [("segment", "string", "dimension", "nominal"),
                 ("customers", "integer", "measure", "quantitative"),
                 ("revenue", "real", "measure", "quantitative")],
}


def ds_id(name: str) -> str:
    return f"federated.{name}0001"


def datasource_xml(name: str, cols) -> str:
    tid = f"textscan.{name}0001"
    rel_cols = "\n".join(
        f"              <column datatype='{dt}' name='{c}' ordinal='{i}' />"
        for i, (c, dt, _, _) in enumerate(cols))
    meta = "\n".join(
        f"""          <metadata-record class='column'>
            <remote-name>{c}</remote-name>
            <remote-type>{ {'real': 5, 'integer': 20, 'string': 129, 'date': 7}[dt] }</remote-type>
            <local-name>[{c}]</local-name>
            <parent-name>[{name}.csv]</parent-name>
            <remote-alias>{c}</remote-alias>
            <ordinal>{i}</ordinal>
            <local-type>{dt}</local-type>
            <aggregation>{'Sum' if role == 'measure' else ('Year' if dt == 'date' else 'Count')}</aggregation>
            <contains-null>true</contains-null>
          </metadata-record>"""
        for i, (c, dt, role, _) in enumerate(cols))
    col_defs = "\n".join(
        f"      <column caption='{c.replace('_', ' ').title()}' datatype='{dt}' name='[{c}]' role='{role}' type='{t}' />"
        for c, dt, role, t in cols)
    return f"""    <datasource caption='{name}' inline='true' name='{ds_id(name)}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='dashboard' name='{tid}'>
            <connection class='textscan' directory='{escape(str(DATA_DIR))}' filename='{name}.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='{tid}' name='{name}.csv' table='[{name}#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_GB' separator=','>
{rel_cols}
          </columns>
        </relation>
        <metadata-records>
{meta}
        </metadata-records>
      </connection>
{col_defs}
      <extract count='-1' enabled='true' units='records'>
        <connection access_mode='readonly' authentication='auth-none' author-locale='en_GB' class='hyper' dbname='{escape(str(EXTRACT_DIR / (name + '.hyper')))}' default-settings='hyper' schema='Extract' sslmode='' tablename='Extract' update-time='12/01/2026 02:10:00 AM' username='tableau_internal_user'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
        </connection>
      </extract>
    </datasource>"""


def dep(name, cols_used):
    """datasource-dependencies block. cols_used: list of (col, derivation, inst_name, inst_type)."""
    cols = {c: (dt, role, t) for c, dt, role, t in SOURCES[name]}
    parts = []
    for c, deriv, inst, itype in cols_used:
        dt, role, t = cols[c]
        parts.append(f"            <column datatype='{dt}' name='[{c}]' role='{role}' type='{t}' />")
        parts.append(f"            <column-instance column='[{c}]' derivation='{deriv}' name='[{inst}]' pivot='key' type='{itype}' />")
    return (f"          <datasource-dependencies datasource='{ds_id(name)}'>\n"
            + "\n".join(parts) + "\n          </datasource-dependencies>")


def worksheet(title, name, cols_used, rows, cols, mark, extra_view="", text_enc="", fmt=""):
    ds = ds_id(name)
    return f"""    <worksheet name='{escape(title)}'>
      <layout-options>
        <title><formatted-text><run bold='true' fontsize='13'>{escape(title)}</run></formatted-text></title>
      </layout-options>
      <table>
        <view>
          <datasources><datasource caption='{name}' name='{ds}' /></datasources>
{dep(name, cols_used)}
{extra_view}
          <aggregation value='true' />
        </view>
        <style>{fmt}</style>
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view><breakdown value='auto' /></view>
            <mark class='{mark}' />
            {text_enc}
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
    </worksheet>"""


def money_fmt(field):
    return (f"<style-rule element='cell'><format attr='text-format' field='{field}' value='C&quot;£&quot;#,##0' /></style-rule>"
            f"<style-rule element='axis'><format attr='text-format' field='{field}' value='C&quot;£&quot;#,##0,K' /></style-rule>")


def build() -> str:
    m, p, c, s, k = (ds_id(n) for n in ["monthly", "products", "countries", "segments", "kpis"])
    sheets = []
    sheets.append(worksheet(
        "Monthly Revenue (Dec 2009 - Nov 2011)", "monthly",
        [("month", "Month-Trunc", "tmn:month:qk", "quantitative"),
         ("revenue", "Sum", "sum:revenue:qk", "quantitative")],
        f"[{m}].[sum:revenue:qk]", f"[{m}].[tmn:month:qk]", "Line",
        fmt=money_fmt(f"[{m}].[sum:revenue:qk]")))
    sheets.append(worksheet(
        "Top 10 Products by Revenue", "products",
        [("product", "None", "none:product:nk", "nominal"),
         ("revenue", "Sum", "sum:revenue:qk", "quantitative")],
        f"[{p}].[none:product:nk]", f"[{p}].[sum:revenue:qk]", "Bar",
        extra_view=f"          <sort class='computed' column='[{p}].[none:product:nk]' direction='DESC' using='[{p}].[sum:revenue:qk]' />",
        fmt=money_fmt(f"[{p}].[sum:revenue:qk]")))
    sheets.append(worksheet(
        "Top 10 Countries by Revenue", "countries",
        [("country", "None", "none:country:nk", "nominal"),
         ("revenue", "Sum", "sum:revenue:qk", "quantitative")],
        f"[{c}].[none:country:nk]", f"[{c}].[sum:revenue:qk]", "Bar",
        extra_view=f"          <sort class='computed' column='[{c}].[none:country:nk]' direction='DESC' using='[{c}].[sum:revenue:qk]' />",
        fmt=money_fmt(f"[{c}].[sum:revenue:qk]")))
    sheets.append(worksheet(
        "Revenue by Customer Segment (RFM)", "segments",
        [("segment", "None", "none:segment:nk", "nominal"),
         ("revenue", "Sum", "sum:revenue:qk", "quantitative")],
        f"[{s}].[none:segment:nk]", f"[{s}].[sum:revenue:qk]", "Bar",
        extra_view=f"          <sort class='computed' column='[{s}].[none:segment:nk]' direction='DESC' using='[{s}].[sum:revenue:qk]' />",
        fmt=money_fmt(f"[{s}].[sum:revenue:qk]")))
    kpi_defs = [("Total Revenue", "revenue", "C&quot;£&quot;#,##0"),
                ("Orders", "orders", "n#,##0"),
                ("Customers", "customers", "n#,##0"),
                ("Average Order Value", "avg_order_value", "C&quot;£&quot;#,##0.00")]
    for title, col, fmtv in kpi_defs:
        inst = f"sum:{col}:qk"
        sheets.append(worksheet(
            title, "kpis", [(col, "Sum", inst, "quantitative")], "", "", "Text",
            text_enc=(f"<encodings><text column='[{k}].[{inst}]' /></encodings>"
                      "<customized-label><formatted-text>"
                      f"<run bold='true' fontsize='22'>&lt;[{k}].[{inst}]&gt;</run>"
                      "</formatted-text></customized-label>"),
            fmt=(f"<style-rule element='cell'><format attr='text-format' field='[{k}].[{inst}]' value='{fmtv}' /></style-rule>")))

    def zone(zid, name, x, y, w, h):
        return f"          <zone h='{h}' id='{zid}' name='{escape(name)}' show-title='true' w='{w}' x='{x}' y='{y}' />"

    title_zone = ("          <zone h='5000' id='10' type-v2='text' w='100000' x='0' y='0'>"
                  "<formatted-text><run bold='true' fontsize='20'>UK Online Retail - Sales &amp; Customer Dashboard</run>"
                  "</formatted-text></zone>\n"
                  "          <zone h='3000' id='12' type-v2='text' w='100000' x='0' y='5000'>"
                  "<formatted-text><run fontsize='11'>Dec 2009 - Dec 2011 | 779,425 sales | 5,878 customers | Analysis by Aakash Ravichandran</run>"
                  "</formatted-text></zone>")
    insight_zone = ("          <zone h='9000' id='11' type-v2='text' w='100000' x='0' y='91000'>"
                    "<formatted-text><run bold='true'>Key insights: </run>"
                    "<run>Top 20% of customers = 77% of revenue | Revenue doubles Sep-Nov (Christmas) | "
                    "Champions segment = 59% of revenue | 232 lapsed 'At Risk' customers worth GBP 0.5M to win back | UK = 83% of revenue</run>"
                    "</formatted-text></zone>")
    zones = "\n".join([
        title_zone,
        zone(1, "Total Revenue", 0, 8000, 25000, 10000),
        zone(6, "Orders", 25000, 8000, 25000, 10000),
        zone(7, "Customers", 50000, 8000, 25000, 10000),
        zone(8, "Average Order Value", 75000, 8000, 25000, 10000),
        zone(2, "Monthly Revenue (Dec 2009 - Nov 2011)", 0, 18000, 100000, 27000),
        zone(3, "Top 10 Products by Revenue", 0, 45000, 34000, 46000),
        zone(4, "Top 10 Countries by Revenue", 34000, 45000, 33000, 46000),
        zone(5, "Revenue by Customer Segment (RFM)", 67000, 45000, 33000, 46000),
        insight_zone,
    ])
    dashboard = f"""  <dashboards>
    <dashboard name='UK Online Retail Dashboard'>
      <style />
      <size maxheight='900' maxwidth='1400' minheight='900' minwidth='1400' />
      <zones>
        <zone h='100000' id='9' type-v2='layout-basic' w='100000' x='0' y='0'>
{zones}
        </zone>
      </zones>
    </dashboard>
  </dashboards>"""

    datasources = "\n".join(datasource_xml(n, cols) for n, cols in SOURCES.items())
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2026.3.0 (20263.26.1120.1648)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <preferences />
  <datasources>
{datasources}
  </datasources>
  <worksheets>
{chr(10).join(sheets)}
  </worksheets>
{dashboard}
</workbook>
"""


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print("Wrote", OUT)
