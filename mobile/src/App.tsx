import React, { useState } from "react";
import { SafeAreaView, StyleSheet, Text, TextInput, TouchableOpacity, View, ScrollView } from "react-native";
import { mobileFetch, setToken } from "./api/client";

type Screen = "home" | "checkin" | "classes" | "workout";

export default function App() {
  const [tokenReady, setTokenReady] = useState(false);
  const [screen, setScreen] = useState<Screen>("home");
  const [email, setEmail] = useState("owner@gymflow.demo");
  const [password, setPassword] = useState("DemoPass123!");
  const [status, setStatus] = useState<string>("");
  const [summary, setSummary] = useState<string>("");

  const handleLogin = async () => {
    try {
      const res = await mobileFetch<{ access_token: string; gym: { name: string } }>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      setTokenReady(true);
      setStatus(`Signed in to ${res.gym.name}`);
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Login failed");
    }
  };

  const loadSummary = async () => {
    try {
      const data = await mobileFetch<{ kpis: { active_members: number; mrr: number; checkins_7d: number } }>(
        "/api/v1/analytics/dashboard"
      );
      setSummary(`Active: ${data.kpis.active_members} | MRR: ${data.kpis.mrr} | 7d Check-ins: ${data.kpis.checkins_7d}`);
    } catch (e) {
      setSummary(e instanceof Error ? e.message : "Could not load summary");
    }
  };

  if (!tokenReady) {
    return (
      <SafeAreaView style={styles.root}>
        <Text style={styles.title}>GymFlow AI Mobile</Text>
        <TextInput style={styles.input} value={email} onChangeText={setEmail} autoCapitalize="none" placeholder="Email" placeholderTextColor="#64748b" />
        <TextInput style={styles.input} value={password} onChangeText={setPassword} secureTextEntry placeholder="Password" placeholderTextColor="#64748b" />
        <TouchableOpacity style={styles.btn} onPress={handleLogin}><Text style={styles.btnText}>Sign In</Text></TouchableOpacity>
        {!!status && <Text style={styles.note}>{status}</Text>}
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.root}>
      <Text style={styles.title}>GymFlow Companion</Text>
      <Text style={styles.note}>{status}</Text>
      <ScrollView style={{ flex: 1, marginVertical: 12 }}>
        {screen === "home" && (
          <View>
            <TouchableOpacity style={styles.btn} onPress={loadSummary}><Text style={styles.btnText}>Refresh Live KPIs</Text></TouchableOpacity>
            {!!summary && <Text style={styles.note}>{summary}</Text>}
          </View>
        )}
        {screen === "checkin" && <Text style={styles.note}>QR & Desk Check-In endpoint: POST /api/v1/members/&#123;id&#125;/check-in</Text>}
        {screen === "classes" && <Text style={styles.note}>Class schedule & waitlist booking: GET /api/v1/classes</Text>}
        {screen === "workout" && <Text style={styles.note}>AI Workout Generator: POST /api/v1/ai/workout-plan</Text>}
      </ScrollView>
      <View style={styles.tabRow}>
        {(["home", "checkin", "classes", "workout"] as Screen[]).map((tab) => (
          <TouchableOpacity key={tab} style={[styles.tab, screen === tab && styles.tabActive]} onPress={() => setScreen(tab)}>
            <Text style={styles.tabText}>{tab.toUpperCase()}</Text>
          </TouchableOpacity>
        ))}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#020617", padding: 20 },
  title: { color: "#f8fafc", fontSize: 22, fontWeight: "700", marginBottom: 12 },
  input: { backgroundColor: "#0f172a", color: "#fff", borderRadius: 10, padding: 12, marginBottom: 10, borderWidth: 1, borderColor: "#334155" },
  btn: { backgroundColor: "#10b981", borderRadius: 10, padding: 14, alignItems: "center", marginBottom: 10 },
  btnText: { color: "#020617", fontWeight: "700" },
  note: { color: "#94a3b8", marginTop: 8, lineHeight: 20 },
  tabRow: { flexDirection: "row", justifyContent: "space-between", borderTopWidth: 1, borderColor: "#1e293b", paddingTop: 10 },
  tab: { paddingVertical: 8, paddingHorizontal: 10, borderRadius: 8 },
  tabActive: { backgroundColor: "#064e3b" },
  tabText: { color: "#e2e8f0", fontSize: 11, fontWeight: "600" },
});