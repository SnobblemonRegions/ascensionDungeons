package com.ascensiondungeons.run;
import java.util.*;
/** Frozen encounter membership and actual terminal receipt gate. No persistence or reward authority. */
public final class AuthoredVictoryProof {
 private final Set<UUID> roster;
 private final Set<UUID> bosses=new HashSet<>(),defeated=new HashSet<>(),receipts=new HashSet<>();
 public AuthoredVictoryProof(Collection<UUID> roster){this.roster=Set.copyOf(roster);if(this.roster.isEmpty()||this.roster.size()>4||this.roster.size()!=roster.size())throw new IllegalArgumentException("Frozen party required");}
 public void boss(UUID target){Objects.requireNonNull(target);if(!bosses.contains(target)&&bosses.size()>=32)throw new IllegalStateException("Authored boss budget exhausted");bosses.add(target);}
 public boolean terminal(UUID owner,UUID target,UUID receipt,boolean accepted,boolean observed,double hpLost,boolean terminal){
  if(!roster.contains(owner)||!bosses.contains(target)||receipt==null||!accepted||!observed||!Double.isFinite(hpLost)||hpLost<=0||!terminal||defeated.contains(target)||receipts.contains(receipt))return false;
  receipts.add(receipt);defeated.add(target);return true;
 }
 public boolean defeated(UUID target){return target!=null&&defeated.contains(target);}
}
