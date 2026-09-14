from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="API Endpoints Hierarchy" id="api-endpoints">

    <mxGraphModel
      dx="1600"
      dy="1000"
      grid="1"
      gridSize="10"
      guides="1"
      tooltips="1"
      connect="1"
      arrows="1"
      fold="1"
      page="1"
      pageScale="1"
      pageWidth="1600"
      pageHeight="1200">

      <root>

        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- ================================= -->
        <!-- API ROOT -->
        <!-- ================================= -->

        <mxCell
          id="api"
          value="&lt;b&gt;Auto Scheduler API&lt;/b&gt;&lt;br&gt;FastAPI Backend&lt;br&gt;&lt;br&gt;/api/v1"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=3;fontSize=18;"
          vertex="1"
          parent="1">

          <mxGeometry x="650" y="30" width="300" height="100" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- TIMETABLE RESOURCE -->
        <!-- ================================= -->

        <mxCell
          id="timetables"
          value="&lt;b&gt;Timetables Resource&lt;/b&gt;&lt;br&gt;/api/v1/timetables/"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=16;"
          vertex="1"
          parent="1">

          <mxGeometry x="650" y="170" width="300" height="80" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- GET ALL -->
        <!-- ================================= -->

        <mxCell
          id="getAll"
          value="&lt;b&gt;GET&lt;/b&gt;&lt;br&gt;/api/v1/timetables/"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="80" y="330" width="270" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="getAllInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="20" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="getAllParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="220" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="getAllOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;list[TimetableModel]"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="120" y="545" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- GET ONE -->
        <!-- ================================= -->

        <mxCell
          id="getOne"
          value="&lt;b&gt;GET&lt;/b&gt;&lt;br&gt;/api/v1/timetables/{timetable_id}"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#eaf4e8;strokeColor=#82b366;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="410" y="330" width="270" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="getOneInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="350" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="getOneParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="550" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="getOneOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#82b366;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="450" y="545" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- POST -->
        <!-- ================================= -->

        <mxCell
          id="post"
          value="&lt;b&gt;POST&lt;/b&gt;&lt;br&gt;/api/v1/timetables/"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="740" y="330" width="270" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="postInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;Timetable data&lt;br&gt;(request body)"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="680" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="postParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;Request body"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="880" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="postOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="780" y="545" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- RENAME -->
        <!-- ================================= -->

        <mxCell
          id="rename"
          value="&lt;b&gt;PATCH&lt;/b&gt;&lt;br&gt;/api/v1/timetables/rename/{timetable_id}"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="1070" y="330" width="300" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="renameInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;Rename data"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1010" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="renameParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1210" y="450" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="renameOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1110" y="545" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- RERUN -->
        <!-- ================================= -->

        <mxCell
          id="rerun"
          value="&lt;b&gt;PATCH&lt;/b&gt;&lt;br&gt;/api/v1/timetables/rerun/{timetable_id}"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="80" y="700" width="300" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="rerunInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;Rerun request/data"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="20" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="rerunParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="220" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="rerunOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="120" y="915" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- PATCH TIMETABLE -->
        <!-- ================================= -->

        <mxCell
          id="patch"
          value="&lt;b&gt;PATCH&lt;/b&gt;&lt;br&gt;/api/v1/timetables/{timetable_id}"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="430" y="700" width="300" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="patchInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;Updated timetable data"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="370" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="patchParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="570" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="patchOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#d6b656;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="470" y="915" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- DELETE -->
        <!-- ================================= -->

        <mxCell
          id="delete"
          value="&lt;b&gt;DELETE&lt;/b&gt;&lt;br&gt;/api/v1/timetables/{timetable_id}"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="780" y="700" width="300" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="deleteInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#b85450;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="720" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="deleteParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#b85450;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="920" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="deleteOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;TimetableModel | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#b85450;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="820" y="915" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- LST UTILIZATION -->
        <!-- ================================= -->

        <mxCell
          id="lst"
          value="&lt;b&gt;GET&lt;/b&gt;&lt;br&gt;/api/v1/timetables/{timetable_id}/lst_windows_utilization"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="1130" y="700" width="330" height="75" as="geometry"/>

        </mxCell>

        <mxCell
          id="lstInput"
          value="&lt;b&gt;INPUT&lt;/b&gt;&lt;br&gt;None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#9673a6;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1070" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="lstParams"
          value="&lt;b&gt;PARAMETERS&lt;/b&gt;&lt;br&gt;timetable_id"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#9673a6;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1270" y="820" width="180" height="65" as="geometry"/>

        </mxCell>

        <mxCell
          id="lstOutput"
          value="&lt;b&gt;OUTPUT&lt;/b&gt;&lt;br&gt;dict[str, Any] | None"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#9673a6;fontSize=12;"
          vertex="1"
          parent="1">

          <mxGeometry x="1170" y="915" width="180" height="65" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- HEALTH -->
        <!-- ================================= -->

        <mxCell
          id="health"
          value="&lt;b&gt;GET&lt;/b&gt;&lt;br&gt;/api/v1/health"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="650" y="1060" width="300" height="75" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- MAIN RELATIONSHIPS -->
        <!-- ================================= -->

        <mxCell id="e1"
          edge="1" parent="1"
          source="api" target="timetables"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Endpoints -->

        <mxCell id="e2"
          edge="1" parent="1"
          source="timetables" target="getAll"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

        <mxCell id="e3"
          edge="1" parent="1"
          source="timetables" target="getOne"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

        <mxCell id="e4"
          edge="1" parent="1"
          source="timetables" target="post"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

        <mxCell id="e5"
          edge="1" parent="1"
          source="timetables" target="rename"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Input / Parameters / Output relationships -->

        <mxCell id="e6" edge="1" parent="1" source="getAll" target="getAllInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e7" edge="1" parent="1" source="getAll" target="getAllParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e8" edge="1" parent="1" source="getAll" target="getAllOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <mxCell id="e9" edge="1" parent="1" source="getOne" target="getOneInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e10" edge="1" parent="1" source="getOne" target="getOneParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e11" edge="1" parent="1" source="getOne" target="getOneOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <mxCell id="e12" edge="1" parent="1" source="post" target="postInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e13" edge="1" parent="1" source="post" target="postParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e14" edge="1" parent="1" source="post" target="postOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <mxCell id="e15" edge="1" parent="1" source="rename" target="renameInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e16" edge="1" parent="1" source="rename" target="renameParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e17" edge="1" parent="1" source="rename" target="renameOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <!-- Remaining endpoints -->

        <mxCell id="e18" edge="1" parent="1" source="api" target="rerun"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e19" edge="1" parent="1" source="api" target="patch"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e20" edge="1" parent="1" source="api" target="delete"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e21" edge="1" parent="1" source="api" target="lst"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e22" edge="1" parent="1" source="api" target="health"
          style="edgeStyle=orthogonalEdgeStyle;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <!-- Rerun -->

        <mxCell id="e23" edge="1" parent="1" source="rerun" target="rerunInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e24" edge="1" parent="1" source="rerun" target="rerunParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e25" edge="1" parent="1" source="rerun" target="rerunOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <!-- Patch -->

        <mxCell id="e26" edge="1" parent="1" source="patch" target="patchInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e27" edge="1" parent="1" source="patch" target="patchParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e28" edge="1" parent="1" source="patch" target="patchOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <!-- Delete -->

        <mxCell id="e29" edge="1" parent="1" source="delete" target="deleteInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e30" edge="1" parent="1" source="delete" target="deleteParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e31" edge="1" parent="1" source="delete" target="deleteOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>


        <!-- LST -->

        <mxCell id="e32" edge="1" parent="1" source="lst" target="lstInput"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e33" edge="1" parent="1" source="lst" target="lstParams"
          style="dashed=1;endArrow=open;"><mxGeometry relative="1" as="geometry"/></mxCell>

        <mxCell id="e34" edge="1" parent="1" source="lst" target="lstOutput"
          style="dashed=1;endArrow=block;"><mxGeometry relative="1" as="geometry"/></mxCell>

      </root>

    </mxGraphModel>

  </diagram>
</mxfile>
'''
path = Path("api.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")