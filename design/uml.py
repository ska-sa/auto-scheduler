from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="Auto Scheduler Use Case Diagram" id="auto-scheduler-use-case">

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
      pageWidth="1600"
      pageHeight="1000">

      <root>

        <!-- Root -->
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- ============================= -->
        <!-- SYSTEM BOUNDARY -->
        <!-- ============================= -->

        <mxCell
          id="system"
          value="AUTO SCHEDULER SYSTEM"
          style="rounded=0;whiteSpace=wrap;html=1;strokeWidth=2;fillColor=none;verticalAlign=top;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="300"
            y="40"
            width="800"
            height="750"
            as="geometry"/>

        </mxCell>


        <!-- ============================= -->
        <!-- ACTOR: SCHEDULER -->
        <!-- ============================= -->

        <mxCell
          id="scheduler"
          value="Scheduler"
          style="shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="80"
            y="330"
            width="100"
            height="140"
            as="geometry"/>

        </mxCell>


        <!-- ============================= -->
        <!-- ACTOR: ADMIN -->
        <!-- ============================= -->

        <mxCell
          id="admin"
          value="Administrator"
          style="shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="1160"
            y="330"
            width="120"
            height="140"
            as="geometry"/>

        </mxCell>


        <!-- ============================= -->
        <!-- USE CASES -->
        <!-- ============================= -->

        <mxCell
          id="authenticate"
          value="Authenticate User"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="90"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="dashboard"
          value="View Dashboard"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="170"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="viewTimetables"
          value="View Timetables"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="250"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="generate"
          value="Generate Timetable"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="330"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="edit"
          value="Edit Timetable"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="410"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="details"
          value="View Timetable Details"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="490"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="calendar"
          value="View Calendar"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="570"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="utilization"
          value="View Utilization Statistics"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="650"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="export"
          value="Export Timetable"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="570"
            y="730"
            width="260"
            height="55"
            as="geometry"/>

        </mxCell>


        <!-- ============================= -->
        <!-- ADMIN ONLY -->
        <!-- ============================= -->

        <mxCell
          id="manageUsers"
          value="Manage Users"
          style="ellipse;whiteSpace=wrap;html=1;fontSize=13;fillColor=#fff2cc;strokeColor=#d6b656;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="870"
            y="490"
            width="200"
            height="55"
            as="geometry"/>

        </mxCell>


        <!-- ============================= -->
        <!-- SCHEDULER RELATIONSHIPS -->
        <!-- ============================= -->

        <mxCell id="s1"
          edge="1"
          parent="1"
          source="scheduler"
          target="authenticate"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s2"
          edge="1"
          parent="1"
          source="scheduler"
          target="dashboard"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s3"
          edge="1"
          parent="1"
          source="scheduler"
          target="viewTimetables"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s4"
          edge="1"
          parent="1"
          source="scheduler"
          target="generate"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s5"
          edge="1"
          parent="1"
          source="scheduler"
          target="edit"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s6"
          edge="1"
          parent="1"
          source="scheduler"
          target="details"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s7"
          edge="1"
          parent="1"
          source="scheduler"
          target="calendar"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s8"
          edge="1"
          parent="1"
          source="scheduler"
          target="utilization"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="s9"
          edge="1"
          parent="1"
          source="scheduler"
          target="export"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>


        <!-- ============================= -->
        <!-- ADMIN RELATIONSHIPS -->
        <!-- ============================= -->

        <mxCell id="a1"
          edge="1"
          parent="1"
          source="admin"
          target="authenticate"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a2"
          edge="1"
          parent="1"
          source="admin"
          target="dashboard"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a3"
          edge="1"
          parent="1"
          source="admin"
          target="viewTimetables"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a4"
          edge="1"
          parent="1"
          source="admin"
          target="generate"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a5"
          edge="1"
          parent="1"
          source="admin"
          target="edit"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a6"
          edge="1"
          parent="1"
          source="admin"
          target="details"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a7"
          edge="1"
          parent="1"
          source="admin"
          target="calendar"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a8"
          edge="1"
          parent="1"
          source="admin"
          target="utilization"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <mxCell id="a9"
          edge="1"
          parent="1"
          source="admin"
          target="export"
          style="endArrow=none;html=1;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

        <!-- ADMIN ONLY USE CASE -->

        <mxCell id="a10"
          edge="1"
          parent="1"
          source="admin"
          target="manageUsers"
          style="endArrow=none;html=1;strokeWidth=2;">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>

      </root>
    </mxGraphModel>
  </diagram>
</mxfile>'''

path = Path("uml.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")