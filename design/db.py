from pathlib import Path

drawio = r'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net" modified="2026-09-09T07:30:00.000Z" agent="Mozilla/5.0" version="24.7.17">

  <diagram id="mongodb-schema" name="MongoDB Document Schema">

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
      pageHeight="1000"
      math="0"
      shadow="0">

      <root>

        <!-- ROOT -->
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>


        <!-- ===================================================== -->
        <!-- MONGODB BOUNDARY -->
        <!-- ===================================================== -->

        <mxCell
          id="mongodb"
          value="&lt;b&gt;MongoDB Database&lt;/b&gt;&lt;br&gt;Auto Scheduler"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#666666;strokeWidth=3;verticalAlign=top;align=left;spacingTop=15;spacingLeft=20;fontSize=20;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="40"
            y="30"
            width="1500"
            height="880"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- TIMETABLE DOCUMENT -->
        <!-- ===================================================== -->

        <mxCell
          id="timetable"
          value="&lt;b&gt;TIMETABLE&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#666666&quot;&gt;MongoDB Document&lt;/font&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;strokeWidth=3;verticalAlign=top;align=left;spacingTop=12;spacingLeft=15;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="100"
            y="120"
            width="560"
            height="610"
            as="geometry"/>

        </mxCell>


        <!-- Timetable Fields -->

        <mxCell
          id="timetableFields"
          value="&lt;b&gt;Fields&lt;/b&gt;&lt;hr&gt;
          &lt;b&gt;_id&lt;/b&gt; : ObjectId&lt;br&gt;
          start_date : Date&lt;br&gt;
          end_date : Date&lt;br&gt;
          proposals : Array&lt;br&gt;
          unavailable_times : Array&lt;br&gt;
          scheduling_method : String&lt;br&gt;
          created_by : String&lt;br&gt;
          csv_filename : String&lt;br&gt;
          date_created : DateTime&lt;br&gt;
          date_modified : DateTime"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#6c8ebf;fontSize=14;align=left;spacingLeft=15;spacingTop=10;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="120"
            y="185"
            width="520"
            height="330"
            as="geometry"/>

        </mxCell>


        <!-- Timetable Proposal Reference -->

        <mxCell
          id="proposalArray"
          value="&lt;b&gt;proposals&lt;/b&gt;&lt;br&gt;Array of Proposal References"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="170"
            y="545"
            width="420"
            height="70"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- UNAVAILABLE TIMES -->
        <!-- ===================================================== -->

        <mxCell
          id="unavailableTimes"
          value="&lt;b&gt;unavailable_times&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#666666&quot;&gt;Embedded Array&lt;/font&gt;&lt;br&gt;&lt;br&gt;Periods during which scheduling is unavailable"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="170"
            y="635"
            width="420"
            height="70"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- PROPOSAL DOCUMENT -->
        <!-- ===================================================== -->

        <mxCell
          id="proposal"
          value="&lt;b&gt;PROPOSAL&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#666666&quot;&gt;MongoDB Document&lt;/font&gt;"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;strokeWidth=3;verticalAlign=top;align=left;spacingTop=12;spacingLeft=15;fontSize=18;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="850"
            y="100"
            width="600"
            height="710"
            as="geometry"/>

        </mxCell>


        <!-- Proposal Fields -->

        <mxCell
          id="proposalFields"
          value="&lt;b&gt;Identity &amp;amp; Description&lt;/b&gt;&lt;hr&gt;
          id : String&lt;br&gt;
          description : String&lt;br&gt;
          proposal_id : String&lt;br&gt;
          owner_email : String&lt;br&gt;&lt;br&gt;

          &lt;b&gt;Instrument Configuration&lt;/b&gt;&lt;hr&gt;
          instrument_product : String&lt;br&gt;
          instrument_integration_time : String&lt;br&gt;
          instrument_band : String&lt;br&gt;
          instrument_pool_resources : String / Set&lt;br&gt;
          instrument_center_freq : String&lt;br&gt;&lt;br&gt;

          &lt;b&gt;Scheduling Constraints&lt;/b&gt;&lt;hr&gt;
          lst_start : Time&lt;br&gt;
          lst_start_end : Time&lt;br&gt;
          simulated_duration : String&lt;br&gt;
          night_obs : String&lt;br&gt;
          avoid_sunrise_sunset : String&lt;br&gt;
          minimum_antennas : String&lt;br&gt;
          general_comments : String"
          style="rounded=0;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#82b366;fontSize=13;align=left;spacingLeft=15;spacingTop=10;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="875"
            y="165"
            width="550"
            height="420"
            as="geometry"/>

        </mxCell>


        <!-- Proposal Scheduling Dates -->

        <mxCell
          id="proposalDates"
          value="&lt;b&gt;Scheduling Dates&lt;/b&gt;&lt;hr&gt;
          preferred_dates_start_date : Array&lt;br&gt;
          preferred_dates_end_date : Array&lt;br&gt;
          scheduled_start_datetime : DateTime&lt;br&gt;
          build_time : Integer"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;strokeWidth=2;fontSize=14;align=left;spacingLeft=15;spacingTop=10;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="900"
            y="615"
            width="500"
            height="110"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- PROPOSAL_ID KEY -->
        <!-- ===================================================== -->

        <mxCell
          id="proposalKey"
          value="&lt;b&gt;proposal_id&lt;/b&gt;&lt;br&gt;Logical Proposal Identifier"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;strokeWidth=2;fontSize=14;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="680"
            y="300"
            width="210"
            height="80"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- RELATIONSHIP -->
        <!-- ===================================================== -->

        <mxCell
          id="timetableProposalRelationship"
          value="references"
          style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=ERmany;startArrow=ERone;strokeWidth=3;"
          edge="1"
          parent="1"
          source="proposalArray"
          target="proposal">

          <mxGeometry
            relative="1"
            as="geometry">

            <Array as="points">
              <mxPoint x="700" y="580"/>
              <mxPoint x="700" y="455"/>
              <mxPoint x="850" y="455"/>
            </Array>

          </mxGeometry>

        </mxCell>


        <!-- Relationship Label -->

        <mxCell
          id="relationshipLabel"
          value="&lt;b&gt;1 : N&lt;/b&gt;&lt;br&gt;One Timetable can reference multiple Proposals"
          style="text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;fontSize=13;fontStyle=1;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="650"
            y="510"
            width="190"
            height="75"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- UNAVAILABLE TIME EXPLANATION -->
        <!-- ===================================================== -->

        <mxCell
          id="unavailableExplanation"
          value="&lt;b&gt;Embedded Data&lt;/b&gt;&lt;br&gt;Unavailable scheduling periods belong to the Timetable document."
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontSize=13;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="250"
            y="760"
            width="350"
            height="80"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- KEY / LEGEND -->
        <!-- ===================================================== -->

        <mxCell
          id="legend"
          value="&lt;b&gt;Legend&lt;/b&gt;&lt;br&gt;&lt;br&gt;
          &lt;font color=&quot;#6c8ebf&quot;&gt;Blue&lt;/font&gt; = Timetable Document&lt;br&gt;
          &lt;font color=&quot;#82b366&quot;&gt;Green&lt;/font&gt; = Proposal Document&lt;br&gt;
          &lt;font color=&quot;#d6b656&quot;&gt;Yellow&lt;/font&gt; = Reference / Identifier&lt;br&gt;
          &lt;font color=&quot;#b85450&quot;&gt;Red&lt;/font&gt; = Embedded Data&lt;br&gt;
          &lt;font color=&quot;#9673a6&quot;&gt;Purple&lt;/font&gt; = Scheduling Data"
          style="rounded=1;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#666666;fontSize=13;align=left;spacingLeft=15;spacingTop=10;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="680"
            y="755"
            width="250"
            height="130"
            as="geometry"/>

        </mxCell>


        <!-- ===================================================== -->
        <!-- DOCUMENT TYPE LABELS -->
        <!-- ===================================================== -->

        <mxCell
          id="timetableCollection"
          value="Collection / Document"
          style="text;html=1;strokeColor=none;fillColor=none;fontSize=12;fontColor=#666666;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="470"
            y="130"
            width="150"
            height="30"
            as="geometry"/>

        </mxCell>


        <mxCell
          id="proposalCollection"
          value="Collection / Document"
          style="text;html=1;strokeColor=none;fillColor=none;fontSize=12;fontColor=#666666;"
          vertex="1"
          parent="1">

          <mxGeometry
            x="1260"
            y="110"
            width="150"
            height="30"
            as="geometry"/>

        </mxCell>


      </root>

    </mxGraphModel>

  </diagram>

</mxfile>
'''

path = Path("db.drawio")
path.write_text(drawio, encoding="utf-8")
print(f"Created: {path}")