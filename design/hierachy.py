from pathlib import Path
drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="Angular Components Guards Interfaces Services">

    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10"
                  guides="1" tooltips="1" connect="1"
                  arrows="1" fold="1" page="1"
                  pageScale="1" pageWidth="1600"
                  pageHeight="1000">

      <root>

        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- APPLICATION -->

        <mxCell id="app"
          value="&lt;b&gt;Auto Scheduler&lt;/b&gt;&lt;br&gt;Angular Application"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=3;fontSize=18;"
          vertex="1"
          parent="1">

          <mxGeometry x="600" y="30" width="300" height="80" as="geometry"/>

        </mxCell>


        <!-- COMPONENTS PACKAGE -->

        <mxCell id="components"
          value="&lt;b&gt;Components&lt;/b&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=16;"
          vertex="1"
          parent="1">

          <mxGeometry x="40" y="180" width="300" height="60" as="geometry"/>

        </mxCell>


        <!-- COMPONENTS -->

        <mxCell id="navbar"
          value="NavbarComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="280" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="calendar"
          value="CalendarComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="340" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="timetables"
          value="TimetablesComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="400" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="bar"
          value="BarChartComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="460" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="user"
          value="UserComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="520" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="generate"
          value="GenerateTimetableComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="580" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="edit"
          value="EditTimetableComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="640" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="details"
          value="TimetableDetailsComponent"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;"
          vertex="1" parent="1">

          <mxGeometry x="40" y="700" width="300" height="45" as="geometry"/>

        </mxCell>


        <!-- SERVICES -->

        <mxCell id="services"
          value="&lt;b&gt;Services&lt;/b&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=16;"
          vertex="1" parent="1">

          <mxGeometry x="430" y="180" width="300" height="60" as="geometry"/>

        </mxCell>

        <mxCell id="timetableService"
          value="TimetableService"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8dc;strokeColor=#d6b656;"
          vertex="1" parent="1">

          <mxGeometry x="430" y="300" width="300" height="50" as="geometry"/>

        </mxCell>

        <mxCell id="lstService"
          value="LstWindowUtilizationService"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8dc;strokeColor=#d6b656;"
          vertex="1" parent="1">

          <mxGeometry x="430" y="380" width="300" height="50" as="geometry"/>

        </mxCell>


        <!-- GUARDS -->

        <mxCell id="guards"
          value="&lt;b&gt;Guards&lt;/b&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;strokeWidth=2;fontSize=16;"
          vertex="1" parent="1">

          <mxGeometry x="820" y="180" width="300" height="60" as="geometry"/>

        </mxCell>

        <mxCell id="timetableGuard"
          value="TimetableGuard"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fbe9e8;strokeColor=#b85450;"
          vertex="1" parent="1">

          <mxGeometry x="820" y="300" width="300" height="50" as="geometry"/>

        </mxCell>


        <!-- INTERFACES -->

        <mxCell id="interfaces"
          value="&lt;b&gt;Interfaces / Data Models&lt;/b&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=16;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="180" width="300" height="60" as="geometry"/>

        </mxCell>

        <mxCell id="timetable"
          value="Timetable"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="280" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="timetableModel"
          value="TimetableModel"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="335" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="proposal"
          value="Proposal"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="390" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="proposalModel"
          value="ProposalModel"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="445" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="unavailable"
          value="UnavailableTime"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="500" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="unavailableModel"
          value="UnavailableTimeModel"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="555" width="300" height="45" as="geometry"/>

        </mxCell>

        <mxCell id="lstModel"
          value="LstWindowUtilization"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f1e8f4;strokeColor=#9673a6;"
          vertex="1" parent="1">

          <mxGeometry x="1210" y="610" width="300" height="45" as="geometry"/>

        </mxCell>


        <!-- APPLICATION TO PACKAGES -->

        <mxCell id="a1"
          edge="1" parent="1"
          source="app" target="components"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeWidth=2;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a2"
          edge="1" parent="1"
          source="app" target="services"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeWidth=2;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a3"
          edge="1" parent="1"
          source="app" target="guards"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeWidth=2;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a4"
          edge="1" parent="1"
          source="app" target="interfaces"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeWidth=2;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>


        <!-- COMPONENT TO SERVICE DEPENDENCIES -->

        <mxCell id="d1"
          edge="1" parent="1"
          source="timetables" target="timetableService"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d2"
          edge="1" parent="1"
          source="generate" target="timetableService"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d3"
          edge="1" parent="1"
          source="edit" target="timetableService"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d4"
          edge="1" parent="1"
          source="calendar" target="lstService"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>


        <!-- SERVICE TO INTERFACE DEPENDENCIES -->

        <mxCell id="d5"
          edge="1" parent="1"
          source="timetableService" target="timetable"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d6"
          edge="1" parent="1"
          source="timetableService" target="proposal"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d7"
          edge="1" parent="1"
          source="timetableService" target="unavailable"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="d8"
          edge="1" parent="1"
          source="lstService" target="lstModel"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>


        <!-- GUARD -->

        <mxCell id="d9"
          edge="1" parent="1"
          source="timetableGuard" target="timetables"
          style="dashed=1;endArrow=open;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

      </root>

    </mxGraphModel>

  </diagram>
</mxfile>'''

path = Path("hierachy.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")