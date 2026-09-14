from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="Integrated System Overview" id="integrated-system">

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

        <!-- ================================= -->
        <!-- FRONTEND BOUNDING BOX -->
        <!-- ================================= -->

        <mxCell
          id="frontend"
          value="&lt;b&gt;FRONTEND&lt;/b&gt;&lt;br&gt;Angular Application"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#6c8ebf;strokeWidth=3;verticalAlign=top;align=left;spacingTop=15;spacingLeft=20;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry x="40" y="40" width="560" height="720" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- FRONTEND SERVICES -->
        <!-- ================================= -->

        <mxCell
          id="frontendServices"
          value="&lt;b&gt;Angular Services&lt;/b&gt;&lt;br&gt;&lt;br&gt;Timetable Service&lt;br&gt;LST Window Utilization Service"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;fontSize=14;"
          vertex="1"
          parent="1">
          <mxGeometry x="140" y="570" width="320" height="110" as="geometry"/>
        </mxCell>


        <!-- ================================= -->
        <!-- API CONNECTION -->
        <!-- ================================= -->

        <mxCell
          id="api"
          value="&lt;b&gt;REST API&lt;/b&gt;&lt;br&gt;HTTP / JSON&lt;br&gt;/api/v1"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=3;fontSize=16;"
          vertex="1"
          parent="1">

          <mxGeometry x="650" y="330" width="180" height="100" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- BACKEND BOUNDING BOX -->
        <!-- ================================= -->

        <mxCell
          id="backend"
          value="&lt;b&gt;BACKEND&lt;/b&gt;&lt;br&gt;Python / FastAPI Server + Database"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#82b366;strokeWidth=3;verticalAlign=top;align=left;spacingTop=15;spacingLeft=20;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry x="880" y="40" width="470" height="720" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- BACKEND API -->
        <!-- ================================= -->

        <mxCell
          id="backendApi"
          value="&lt;b&gt;FastAPI Server&lt;/b&gt;&lt;br&gt;&lt;br&gt;Timetable Endpoints&lt;br&gt;User Endpoints&lt;br&gt;Health Endpoint&lt;br&gt;LST Utilization"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="940" y="130" width="350" height="150" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- APPLICATION LOGIC -->
        <!-- ================================= -->

        <mxCell
          id="services"
          value="&lt;b&gt;Application Services&lt;/b&gt;&lt;br&gt;&lt;br&gt;Timetable Service&lt;br&gt;Scheduling / Generation&lt;br&gt;LST Window Utilization&lt;br&gt;Validation / Processing"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="940" y="330" width="350" height="160" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- DATABASE -->
        <!-- ================================= -->

        <mxCell
          id="database"
          value="&lt;b&gt;MongoDB Database&lt;/b&gt;&lt;br&gt;&lt;br&gt;Timetables&lt;br&gt;Proposals / Metadata&lt;br&gt;User / System Data"
          style="shape=cylinder;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;fillColor=#f5f5f5;strokeColor=#666666;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry x="940" y="550" width="350" height="140" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- CONNECTIONS -->
        <!-- ================================= -->

        <!-- Frontend services to API -->

        <mxCell
          id="connection1"
          edge="1"
          parent="1"
          source="frontendServices"
          target="api"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=3;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- API to backend -->

        <mxCell
          id="connection2"
          edge="1"
          parent="1"
          source="api"
          target="backendApi"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=3;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Backend API to services -->

        <mxCell
          id="connection3"
          edge="1"
          parent="1"
          source="backendApi"
          target="services"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- Services to database -->

        <mxCell
          id="connection4"
          edge="1"
          parent="1"
          source="services"
          target="database"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <!-- ================================= -->
        <!-- COMPONENT TO SERVICE CONNECTIONS -->
        <!-- ================================= -->

        <mxCell
          id="c1"
          edge="1"
          parent="1"
          source="timetables"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="c2"
          edge="1"
          parent="1"
          source="generate"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="c3"
          edge="1"
          parent="1"
          source="edit"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="c4"
          edge="1"
          parent="1"
          source="details"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="c5"
          edge="1"
          parent="1"
          source="calendar"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


        <mxCell
          id="c6"
          edge="1"
          parent="1"
          source="chart"
          target="frontendServices"
          style="dashed=1;endArrow=open;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>


      </root>

    </mxGraphModel>

  </diagram>
</mxfile>
'''
path = Path('overview.drawio')
path.write_text(drawio, encoding= 'utf-8')
print(f"Created: {path}")