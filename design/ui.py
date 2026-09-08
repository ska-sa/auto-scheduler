from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="Scheduler User Decomposition" id="scheduler-decomposition">

    <mxGraphModel
      dx="1400"
      dy="900"
      grid="1"
      gridSize="10"
      guides="1"
      tooltips="1"
      connect="1"
      arrows="1"
      fold="1"
      page="1"
      pageScale="1"
      pageWidth="1400"
      pageHeight="900">

      <root>

        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- ============================== -->
        <!-- SCHEDULER -->
        <!-- ============================== -->

        <mxCell
          id="scheduler"
          value="&lt;b&gt;SCHEDULER&lt;/b&gt;&lt;br&gt;System User"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=3;fontSize=20;"
          vertex="1"
          parent="1">

          <mxGeometry x="550" y="40" width="300" height="80" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- SIGN IN -->
        <!-- ============================== -->

        <mxCell
          id="signin"
          value="&lt;b&gt;SIGN IN&lt;/b&gt;&lt;br&gt;Authenticate Scheduler"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=3;fontSize=17;"
          vertex="1"
          parent="1">

          <mxGeometry x="550" y="170" width="300" height="80" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- OPERATIONS CONTAINER -->
        <!-- ============================== -->

        <mxCell
          id="operations"
          value="&lt;b&gt;SCHEDULER OPERATIONS&lt;/b&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#82b366;strokeWidth=3;verticalAlign=top;align=left;spacingTop=15;spacingLeft=20;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry x="60" y="310" width="1280" height="480" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- VIEW TIMETABLES -->
        <!-- ============================== -->

        <mxCell
          id="viewTimetables"
          value="&lt;b&gt;VIEW TIMETABLES&lt;/b&gt;&lt;br&gt;&lt;br&gt;Browse existing timetables&lt;br&gt;View available schedules"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="100" y="390" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- GENERATE -->
        <!-- ============================== -->

        <mxCell
          id="generate"
          value="&lt;b&gt;GENERATE TIMETABLE&lt;/b&gt;&lt;br&gt;&lt;br&gt;Submit scheduling request&lt;br&gt;Generate optimized schedule"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="400" y="390" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- EDIT -->
        <!-- ============================== -->

        <mxCell
          id="edit"
          value="&lt;b&gt;EDIT TIMETABLE&lt;/b&gt;&lt;br&gt;&lt;br&gt;Modify schedule&lt;br&gt;Update observations"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="700" y="390" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- DETAILS -->
        <!-- ============================== -->

        <mxCell
          id="details"
          value="&lt;b&gt;VIEW TIMETABLE DETAILS&lt;/b&gt;&lt;br&gt;&lt;br&gt;View schedule information&lt;br&gt;Inspect observations"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="1000" y="390" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- LST UTILIZATION -->
        <!-- ============================== -->

        <mxCell
          id="lst"
          value="&lt;b&gt;VIEW LST UTILIZATION&lt;/b&gt;&lt;br&gt;&lt;br&gt;View LST windows&lt;br&gt;Analyze utilization"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="250" y="590" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- RERUN -->
        <!-- ============================== -->

        <mxCell
          id="rerun"
          value="&lt;b&gt;RERUN TIMETABLE&lt;/b&gt;&lt;br&gt;&lt;br&gt;Rerun scheduling process&lt;br&gt;Generate revised schedule"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="550" y="590" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- EXPORT -->
        <!-- ============================== -->

        <mxCell
          id="export"
          value="&lt;b&gt;EXPORT TIMETABLE&lt;/b&gt;&lt;br&gt;&lt;br&gt;Export generated schedule&lt;br&gt;Download timetable"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="850" y="590" width="260" height="120" as="geometry"/>

        </mxCell>


        <!-- ============================== -->
        <!-- CONNECTIONS -->
        <!-- ============================== -->

        <!-- Scheduler -> Sign In -->

        <mxCell
          id="edge1"
          edge="1"
          parent="1"
          source="scheduler"
          target="signin"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=3;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Sign In -> Operations -->

        <mxCell
          id="edge2"
          edge="1"
          parent="1"
          source="signin"
          target="operations"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=3;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Operations -> individual functions -->

        <mxCell
          id="edge3"
          edge="1"
          parent="1"
          source="operations"
          target="viewTimetables"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge4"
          edge="1"
          parent="1"
          source="operations"
          target="generate"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge5"
          edge="1"
          parent="1"
          source="operations"
          target="edit"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge6"
          edge="1"
          parent="1"
          source="operations"
          target="details"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge7"
          edge="1"
          parent="1"
          source="operations"
          target="lst"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge8"
          edge="1"
          parent="1"
          source="operations"
          target="rerun"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="edge9"
          edge="1"
          parent="1"
          source="operations"
          target="export"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

      </root>

    </mxGraphModel>

  </diagram>
</mxfile>'''


path = Path("ui.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")

