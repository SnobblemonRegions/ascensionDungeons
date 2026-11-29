package com.ascensiondungeons.run;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.function.Predicate;
/** Bounded, disk-only census. A row is an address for inspection, never proof of a redeemable item. No writes or world opens. */
public final class RetainedSourceDiscovery {
 private RetainedSourceDiscovery(){}
 public static final int MAX_ENTRIES=4096;
 public record Row(UUID run,String status,String detail){}
 public record Report(List<Row> rows,int visited,boolean truncated){public Report{rows=List.copyOf(rows);}}
 public static List<UUID> completedCandidates(Report report){return report.rows.stream().filter(row->row.status.equals("COMPLETED")||row.status.equals("DELIVERED")).map(Row::run).toList();}
 public static Report scan(Path worldRoot,Predicate<String> knownDungeon)throws IOException{return scan(worldRoot,knownDungeon,MAX_ENTRIES);}
 static Report scan(Path worldRoot,Predicate<String> knownDungeon,int limit)throws IOException{
  if(limit<1||limit>MAX_ENTRIES)throw new IllegalArgumentException("Bounded discovery limit required");var root=worldRoot.toRealPath();var dimensions=root.resolve("dimensions");var namespace=dimensions.resolve("fantasy");
  if(!Files.exists(dimensions,LinkOption.NOFOLLOW_LINKS))return new Report(List.of(),0,false);
  plain(dimensions);if(!Files.exists(namespace,LinkOption.NOFOLLOW_LINKS))return new Report(List.of(),0,false);plain(namespace);if(!namespace.toRealPath().equals(namespace))throw new IOException("Discovery namespace is not canonical");
  var rows=new ArrayList<Row>();int visited=0;boolean truncated=false;
  try(var children=Files.newDirectoryStream(namespace)){for(var child:children){if(Thread.currentThread().isInterrupted())throw new IOException("Discovery cancelled");if(visited==limit){truncated=true;break;}visited++;var name=child.getFileName().toString();if(!name.matches("gilded_run_[a-f0-9-]{36}"))continue;UUID run;try{run=UUID.fromString(name.substring("gilded_run_".length()));if(!name.equals("gilded_run_"+run))continue;}catch(IllegalArgumentException ignored){continue;}
    if(Files.isSymbolicLink(child)||!Files.isDirectory(child,LinkOption.NOFOLLOW_LINKS)||!child.toRealPath().equals(child)){rows.add(new Row(run,"REVIEW_REQUIRED","Source is not a plain canonical directory"));continue;}
    if(!SettlementRetention.held(child)&&!SettlementRetention.resolved(child)){rows.add(new Row(run,"REVIEW_REQUIRED","Source has no settlement hold; no reward is inferred"));continue;}
    try{var proof=RetainedSourceProof.inspect(root,run,knownDungeon);var outcome=ExtractionOutcome.read(proof.folder());if(outcome.isPresent()&&(!outcome.get().plan().run().equals(run)||!outcome.get().plan().epoch().equals(proof.hold().epoch())))throw new IOException("Outcome and retained source identity disagree");rows.add(new Row(run,SettlementRetention.resolved(child)&&!SettlementRetention.held(child)?"RESOLVED":outcome.map(value->value.phase().name()).orElse("NO_OUTCOME"),"Retained source metadata only; native items still require proof"));}
    catch(IOException|RuntimeException error){rows.add(new Row(run,"REVIEW_REQUIRED",Objects.toString(error.getMessage(),"Source metadata unavailable")));}
  }}rows.sort(Comparator.comparing(row->row.run().toString()));return new Report(rows,visited,truncated);
 }
 private static void plain(Path path)throws IOException{if(Files.isSymbolicLink(path)||!Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS)||!path.toRealPath().equals(path))throw new IOException("Discovery refuses non-canonical namespace directories");}
}

