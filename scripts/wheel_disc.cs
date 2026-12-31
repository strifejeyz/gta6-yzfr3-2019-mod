using System; using System.IO; using System.Linq; using System.Reflection;
// Gives one wheel's collision disc in a built body a new size, with OpenSix's own code (its resize at scale 1, which changes nothing else).
// wheel_disc <OpenSix.Core.dll> <body.bin> <flags> <kind> <wheel bone> <radius> <width> <out.bin>
static class WheelDisc { static int Main(string[] a){ var inv=System.Globalization.CultureInfo.InvariantCulture; Assembly c=Assembly.LoadFrom(a[0]); string ns="OpenSix.Core.Formats.Gta6.Port.Gta6Vehicle";
  Type w=c.GetType(ns+"Wheel",true); object dic=Activator.CreateInstance(typeof(System.Collections.Generic.Dictionary<,>).MakeGenericType(typeof(string),w));
  ((System.Collections.IDictionary)dic).Add(a[4],Activator.CreateInstance(w,new object[]{float.Parse(a[5],inv),float.Parse(a[6],inv)}));
  byte[] r=(byte[])c.GetType(ns+"Resize",true).GetMethod("Scale",BindingFlags.Public|BindingFlags.Static).Invoke(null,new object[]{File.ReadAllBytes(a[1]),ulong.Parse(a[2]),uint.Parse(a[3]),1f,dic});
  File.WriteAllBytes(a[7],r); return 0; } }
