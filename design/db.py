from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net">
  <diagram name="MongoDB Document Structure">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10"
                  guides="1" tooltips="1" connect="1"
                  arrows="1" fold="1" page="1"
                  pageScale="1" pageWidth="1200"
                  pageHeight="800">

      <root>

        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>

        <!-- MongoDB Collection -->
        <mxCell
          id="collection"
          value="MongoDB Collection"
          style="shape=folder;tabWidth=40;tabHeight=20;rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=2;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry x="400" y="40" width="400" height="70" as="geometry"/>

        </mxCell>

        <!-- Document -->
        <mxCell
          id="document"
          value="&lt;b&gt;MongoDB Document&lt;/b&gt;&lt;hr&gt;
          id : String&lt;br&gt;
          hostname : String&lt;br&gt;
          startTime : DateTime&lt;br&gt;
          startTimeLocal : String&lt;br&gt;
          cmdLine : Object&lt;br&gt;
          pid : Integer&lt;br&gt;
          buildinfo : Object"
          style="shape=rectangle;whiteSpace=wrap;html=1;rounded=0;fillColor=#ffffff;strokeColor=#666666;strokeWidth=2;fontSize=15;align=left;spacingLeft=15;spacingTop=10;"
          vertex="1"
          parent="1">

          <mxGeometry x="400" y="170" width="400" height="300" as="geometry"/>

        </mxCell>

        <!-- cmdLine embedded document -->
        <mxCell
          id="cmdLine"
          value="&lt;b&gt;cmdLine&lt;/b&gt;&lt;br&gt;&lt;i&gt;Embedded Document / Object&lt;/i&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=2;fontSize=15;"
          vertex="1"
          parent="1">

          <mxGeometry x="80" y="550" width="300" height="80" as="geometry"/>

        </mxCell>

        <!-- buildinfo embedded document -->
        <mxCell
          id="buildinfo"
          value="&lt;b&gt;buildinfo&lt;/b&gt;&lt;br&gt;&lt;i&gt;Embedded Document / Object&lt;/i&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=15;"
          vertex="1"
          parent="1">

          <mxGeometry x="820" y="550" width="300" height="80" as="geometry"/>

        </mxCell>

        <!-- Collection -> Document -->
        <mxCell
          id="edge1"
          edge="1"
          parent="1"
          source="collection"
          target="document"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;html=1;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

        <!-- Document -> cmdLine -->
        <mxCell
          id="edge2"
          edge="1"
          parent="1"
          source="document"
          target="cmdLine"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;html=1;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

        <!-- Document -> buildinfo -->
        <mxCell
          id="edge3"
          edge="1"
          parent="1"
          source="document"
          target="buildinfo"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;html=1;strokeWidth=2;">

          <mxGeometry relative="1" as="geometry"/>

        </mxCell>

      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
'''

path = Path("db.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")