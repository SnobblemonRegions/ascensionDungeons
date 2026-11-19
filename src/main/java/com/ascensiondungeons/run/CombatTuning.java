package com.ascensiondungeons.run;

/** Immutable per-side combat settings captured when the real-time engine starts. */
public record CombatTuning(double enemyDamageMultiplier,double partnerDamageMultiplier,
                           double enemyCooldownScale,double partnerCooldownScale,
                           int enemySwiftCapPercent,int enemyMinActionTicks) {
    public CombatTuning {
        if(!Double.isFinite(enemyDamageMultiplier)||enemyDamageMultiplier<0||enemyDamageMultiplier>10
                ||!Double.isFinite(partnerDamageMultiplier)||partnerDamageMultiplier<0||partnerDamageMultiplier>10
                ||!Double.isFinite(enemyCooldownScale)||enemyCooldownScale<.25||enemyCooldownScale>4
                ||!Double.isFinite(partnerCooldownScale)||partnerCooldownScale<.25||partnerCooldownScale>4
                ||enemySwiftCapPercent<0||enemySwiftCapPercent>200||enemyMinActionTicks<8||enemyMinActionTicks>200){
            throw new IllegalArgumentException("Invalid per-side dungeon combat tuning");
        }
    }
    public static CombatTuning defaults(){return new CombatTuning(1,1,1,1,25,16);}
    public double damage(double amount,boolean enemy){
        return amount*(enemy?enemyDamageMultiplier:partnerDamageMultiplier);
    }
    public double cooldown(double ticks,boolean enemy){
        if(Double.isNaN(ticks)||ticks<0)throw new IllegalArgumentException("Invalid move cooldown");
        // Leave room for the current tick when the delay is committed to the action clock.
        return Math.max(1,Math.min(Long.MAX_VALUE/4d,ticks*(enemy?enemyCooldownScale:partnerCooldownScale)));
    }
    public int swift(int rolled,boolean scopedEnemy){
        return scopedEnemy?Math.clamp(rolled,0,enemySwiftCapPercent):Math.max(0,rolled);
    }
    public int actionGap(int rolled,boolean scopedEnemy){
        int interval=(int)(20/(1+swift(rolled,scopedEnemy)/100d));
        return Math.max(scopedEnemy?enemyMinActionTicks:8,interval);
    }
}
